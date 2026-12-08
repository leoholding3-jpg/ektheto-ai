"""Optional local ONNX detectors for AI-generated media.

Weights are fetched from pinned Hugging Face revisions on first use and cached
outside the repository. No submitted media leaves the EKTHETO backend.
"""

from __future__ import annotations

import hashlib
import io
import math
import os
import subprocess
import tempfile
import threading
import urllib.request
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from .media_deepfake import MediaDeepfakeError

IMAGE_MODEL_ID = "TensorFold/detectra-v1"
IMAGE_MODEL_REVISION = "bfe2c876f33d0fe584b3ded3c4fa9b145cae60a0"
IMAGE_MODEL_SHA256 = "1414b9aafaa01a644ed706224973f09b53a1388282104409862df9893b1b962b"
AUDIO_MODEL_ID = "raza-haider-zaidi/audio-deepfake-detection-fyp"
AUDIO_MODEL_REVISION = "ae04e0c247283b3aa10e3697e2440c643de1d4df"
AUDIO_MODEL_SHA256 = {
    "model.onnx": "",
    "model.onnx.data": "",
}

_MODEL_LOCK = threading.Lock()
_IMAGE_SESSION: Any | None = None
_AUDIO_SESSION: Any | None = None


def local_cache_dir() -> Path:
    configured = os.getenv("EKTHETO_MODEL_CACHE", "").strip()
    if configured:
        return Path(configured).expanduser()
    return Path.home() / ".cache" / "ektheto" / "models"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while block := source.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def _download_pinned(repo: str, revision: str, filename: str, target: Path) -> Path:
    filename_key = filename.rsplit("/", 1)[-1]
    expected_checksum = IMAGE_MODEL_SHA256 if repo == IMAGE_MODEL_ID else AUDIO_MODEL_SHA256.get(filename_key)
    if repo == AUDIO_MODEL_ID and not expected_checksum:
        raise MediaDeepfakeError(503, "local_model_checksum_unavailable")
    if target.is_file():
        if expected_checksum:
            try:
                cached_checksum = _sha256_file(target)
            except OSError as exc:
                raise MediaDeepfakeError(503, "local_model_cache_unavailable") from exc
            if cached_checksum == expected_checksum:
                return target
            try:
                target.unlink(missing_ok=True)
            except OSError as exc:
                raise MediaDeepfakeError(503, "local_model_checksum_mismatch") from exc
        else:
            return target
    target.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/{repo}/resolve/{revision}/{filename}?download=true"
    temporary = target.with_suffix(target.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "EKTHETO-local-detectors/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=90) as response, temporary.open("wb") as output:
            while block := response.read(1024 * 1024):
                output.write(block)
        if not temporary.is_file() or temporary.stat().st_size < 1024:
            raise MediaDeepfakeError(503, "local_model_download_failed")
        if expected_checksum:
            checksum = _sha256_file(temporary)
            if checksum != expected_checksum:
                raise MediaDeepfakeError(503, "local_model_checksum_mismatch")
        temporary.replace(target)
        return target
    except MediaDeepfakeError:
        temporary.unlink(missing_ok=True)
        raise
    except Exception as exc:
        temporary.unlink(missing_ok=True)
        raise MediaDeepfakeError(503, "local_model_download_failed") from exc


def local_model_status() -> dict[str, bool]:
    root = local_cache_dir()
    image_path = root / "detectra-v1" / "model.onnx"
    try:
        image_cached = image_path.is_file() and _sha256_file(image_path) == IMAGE_MODEL_SHA256
    except OSError:
        image_cached = False
    try:
        audio_root = root / "spectra-aasist3"
        audio_cached = all(
            bool(expected_checksum)
            and (audio_path := audio_root / filename).is_file()
            and _sha256_file(audio_path) == expected_checksum
            for filename, expected_checksum in AUDIO_MODEL_SHA256.items()
        )
    except OSError:
        audio_cached = False
    return {
        "image_model_cached": image_cached,
        "audio_model_cached": audio_cached,
    }


def _image_session():
    global _IMAGE_SESSION
    if _IMAGE_SESSION is not None:
        return _IMAGE_SESSION
    with _MODEL_LOCK:
        if _IMAGE_SESSION is None:
            try:
                import onnxruntime as ort
            except ImportError as exc:
                raise MediaDeepfakeError(503, "local_image_runtime_missing") from exc
            path = _download_pinned(
                IMAGE_MODEL_ID,
                IMAGE_MODEL_REVISION,
                "onnx/model.onnx",
                local_cache_dir() / "detectra-v1" / "model.onnx",
            )
            try:
                _IMAGE_SESSION = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
            except Exception as exc:
                raise MediaDeepfakeError(503, "local_image_model_load_failed") from exc
    return _IMAGE_SESSION


def _image_tensor(image_bytes: bytes) -> np.ndarray:
    try:
        with Image.open(io.BytesIO(image_bytes)) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            scale = 440 / min(image.size)
            size = (round(image.width * scale), round(image.height * scale))
            image = image.resize(size, Image.Resampling.BILINEAR)
            left = (image.width - 384) // 2
            top = (image.height - 384) // 2
            image = image.crop((left, top, left + 384, top + 384))
            values = np.asarray(image, dtype=np.float32) / 255.0
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise MediaDeepfakeError(422, "invalid_image") from exc
    mean = np.asarray([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.asarray([0.229, 0.224, 0.225], dtype=np.float32)
    return ((values - mean) / std).transpose(2, 0, 1)[None].astype(np.float32)


def analyze_image_local(image_bytes: bytes) -> dict[str, Any]:
    session = _image_session()
    inputs = session.get_inputs()
    if len(inputs) != 1:
        raise MediaDeepfakeError(503, "local_image_model_invalid")
    output = session.run(None, {inputs[0].name: _image_tensor(image_bytes)})
    if not output:
        raise MediaDeepfakeError(503, "local_image_model_invalid")
    raw = float(np.asarray(output[0]).reshape(-1)[0])
    score = 1 / (1 + math.exp(-raw)) if raw >= 0 else math.exp(raw) / (1 + math.exp(raw))
    return {
        "score": score,
        "verdict": "high" if score >= 0.65 else "low" if score <= 0.35 else "inconclusive",
        "provider": "EKTHETO local (Detectra v1 experimental)",
        "model": IMAGE_MODEL_ID,
        "model_revision": IMAGE_MODEL_REVISION,
        "disclaimer": "Modelo local experimental para geração de imagens por IA. Não deteta com fiabilidade edições parciais, manipulação facial ou todos os geradores. A pontuação é um sinal, não uma prova nem uma probabilidade calibrada pela EKTHETO.",
    }


def sample_video_frames(video: bytes, filename: str, max_frames: int = 6) -> list[tuple[float, bytes]]:
    suffix = Path(filename).suffix.lower()
    if suffix not in {".mp4", ".mov", ".webm", ".avi"}:
        raise MediaDeepfakeError(415, "video_format")
    try:
        with tempfile.TemporaryDirectory(prefix="ektheto-video-") as folder:
            video_path = Path(folder) / f"source{suffix}"
            video_path.write_bytes(video)
            duration = _video_duration(video_path)
            timestamps = sorted({round(duration * index / (min(max_frames, max(1, int(duration))) + 1), 2) for index in range(1, min(max_frames, max(1, int(duration))) + 1)})
            frames: list[tuple[float, bytes]] = []
            for index, timestamp in enumerate(timestamps):
                frame_path = Path(folder) / f"frame-{index}.jpg"
                subprocess.run(
                    ["ffmpeg", "-v", "error", "-ss", str(timestamp), "-i", str(video_path), "-frames:v", "1", "-vf", "scale=1280:1280:force_original_aspect_ratio=decrease", "-q:v", "4", str(frame_path)],
                    capture_output=True, timeout=15, check=True,
                )
                if frame_path.is_file():
                    frames.append((timestamp, frame_path.read_bytes()))
            return frames
    except MediaDeepfakeError:
        raise
    except FileNotFoundError as exc:
        raise MediaDeepfakeError(503, "local_video_ffmpeg_missing") from exc
    except Exception as exc:
        raise MediaDeepfakeError(422, "local_video_decode_failed") from exc


def _video_duration(video_path: Path) -> float:
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)],
        capture_output=True, text=True, timeout=12, check=True,
    )
    duration = float(probe.stdout.strip())
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("duration")
    if duration > 60:
        raise MediaDeepfakeError(422, "video_too_long")
    return duration


def analyze_video_local(video: bytes, filename: str) -> dict[str, Any]:
    frames = sample_video_frames(video, filename)
    if not frames:
        raise MediaDeepfakeError(422, "video_no_frames")
    results = [(position, analyze_image_local(frame)) for position, frame in frames]
    scores = [result["score"] for _, result in results]
    return {
        "ai_generated_score": max(scores),
        "frames_analyzed": len(results),
        "frames": [{"position_seconds": position, "ai_generated_score": result["score"], "deepfake_score": None} for position, result in results],
        "provider": "EKTHETO local (Detectra v1 experimental, sampled frames)",
        "disclaimer": "Triagem local de geração visual aplicada a uma amostra de frames. Não é um detetor de deepfake facial nem analisa continuidade temporal ou áudio. Uma manipulação breve pode não ser amostrada.",
    }


def _audio_session():
    global _AUDIO_SESSION
    if _AUDIO_SESSION is not None:
        return _AUDIO_SESSION
    with _MODEL_LOCK:
        if _AUDIO_SESSION is None:
            try:
                import onnxruntime as ort
                import soundfile as sf  # noqa: F401
                import librosa  # noqa: F401
            except ImportError as exc:
                raise MediaDeepfakeError(503, "local_audio_runtime_missing") from exc
            model_path = _download_pinned(
                AUDIO_MODEL_ID, AUDIO_MODEL_REVISION,
                "models/spectra_aasist3_onnx_int8/model.onnx",
                local_cache_dir() / "spectra-aasist3" / "model.onnx",
            )
            # The ONNX graph depends on external data. Fetch it to the same pinned
            # model folder; ONNX Runtime checks the graph when loading the session.
            external_path = model_path.with_name("model.onnx.data")
            _download_pinned(
                AUDIO_MODEL_ID, AUDIO_MODEL_REVISION,
                "models/spectra_aasist3_onnx_int8/model.onnx.data", external_path,
            )
            try:
                _AUDIO_SESSION = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
            except Exception as exc:
                raise MediaDeepfakeError(503, "local_audio_model_load_failed") from exc
    return _AUDIO_SESSION


def validate_audio_local(audio: bytes) -> None:
    try:
        import soundfile as sf
        signal, sample_rate = sf.read(io.BytesIO(audio), dtype="float32", always_2d=True)
        if signal.size == 0 or sample_rate <= 0:
            raise ValueError("empty")
    except Exception as exc:
        raise MediaDeepfakeError(415, "audio_decode_failed") from exc


def analyze_audio_local(audio: bytes, filename: str) -> dict[str, Any]:
    session = _audio_session()
    try:
        import librosa
        import soundfile as sf
        with sf.SoundFile(io.BytesIO(audio)) as source:
            sample_rate = source.samplerate
            if sample_rate <= 0:
                raise ValueError("invalid_sample_rate")
            signal = source.read(frames=30 * sample_rate, dtype="float32", always_2d=True)
        signal = signal.mean(axis=1)
        if sample_rate != 16_000:
            signal = librosa.resample(signal, orig_sr=sample_rate, target_sr=16_000)
        if len(signal) < 16_000:
            raise MediaDeepfakeError(422, "audio_too_short")
        input_meta = session.get_inputs()[0]
        probabilities: list[float] = []
        window = int(4.04 * 16_000)
        for start in range(0, len(signal), window):
            chunk = signal[start:start + window]
            if len(chunk) < 16_000:
                continue
            if len(chunk) < window:
                chunk = np.pad(chunk, (0, window - len(chunk)))
            outputs = session.run(None, {input_meta.name: chunk[None, :].astype(np.float32)})
            logits = np.asarray(outputs[0]).reshape(-1)
            if len(logits) < 2:
                raise ValueError("invalid_logits")
            logits = logits - np.max(logits)
            scores = np.exp(logits) / np.exp(logits).sum()
            probabilities.append(float(scores[0]))
        if not probabilities:
            raise MediaDeepfakeError(422, "audio_too_short")
        return {
            "ai_speech_score": float(np.mean(probabilities)),
            "segments_analyzed": len(probabilities),
            "provider": "EKTHETO local (Spectra-AASIST3)",
            "model": AUDIO_MODEL_ID,
            "model_revision": AUDIO_MODEL_REVISION,
            "disclaimer": "Modelo local experimental de deteção de fala sintética. Analisa até 30 segundos e pode falhar com novos geradores, ruído, música, baixa duração ou idiomas fora da avaliação. A pontuação não identifica quem fala nem prova autenticidade.",
        }
    except MediaDeepfakeError:
        raise
    except Exception as exc:
        raise MediaDeepfakeError(422, "local_audio_decode_failed") from exc
