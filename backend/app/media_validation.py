"""Magic-byte and decoder validation for uploaded audio/video.

Filename extensions and client Content-Type are deliberately ignored as
evidence. A supported container must also be readable by ffprobe and expose a
supported media stream before it is passed to an analysis model.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

MAX_SIGNATURE_BYTES = 64 * 1024

_AUDIO_CODECS = {
    "aac", "alac", "flac", "mp3", "opus", "vorbis",
    "pcm_alaw", "pcm_f16le", "pcm_f24le", "pcm_f32be", "pcm_f32le",
    "pcm_f64be", "pcm_f64le", "pcm_mulaw", "pcm_s16be", "pcm_s16le",
    "pcm_s24be", "pcm_s24le", "pcm_s32be", "pcm_s32le", "pcm_u8",
}
_VIDEO_CODECS = {
    "av1", "h263", "h264", "hevc", "mjpeg", "mpeg2video", "mpeg4",
    "msmpeg4v3", "vp8", "vp9",
}


def _result(
    *,
    valid: bool,
    media_type: str = "desconhecido",
    mime_type: str = "application/octet-stream",
    codec: str = "desconhecido",
    error: str | None = None,
    codec_supported: bool | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "valido": valid,
        "tipo": media_type,
        "mimeType": mime_type,
        "codecDetetado": codec,
    }
    if error:
        result["erro"] = error
    if codec_supported is not None:
        result["codecSuportado"] = codec_supported
    return result


def detect_media_signature(header: bytes) -> dict[str, Any]:
    """Identify supported containers/codecs from bytes, never from filenames."""
    if not header:
        return _result(valid=False, error="ficheiro_vazio")

    if len(header) >= 12 and header[:4] == b"RIFF":
        if header[8:12] == b"WAVE":
            return _result(valid=True, media_type="audio", mime_type="audio/wav", codec="wav-container")
        if header[8:12] == b"AVI ":
            return _result(valid=True, media_type="video", mime_type="video/x-msvideo", codec="avi-container")

    # Core Audio Format (.caf) is a RIFF-like chunked format, but the supplied
    # decoder allowlist does not claim it. Reject it rather than trusting AIFF.
    if header.startswith(b"FORM") and len(header) >= 12 and header[8:12] in {b"AIFF", b"AIFC"}:
        return _result(valid=True, media_type="audio", mime_type="audio/aiff", codec="aiff-container")

    if len(header) >= 12 and header[4:8] == b"ftyp":
        brands = {header[8:12], *[header[index:index + 4] for index in range(16, min(len(header), 64), 4)]}
        audio_brands = {b"M4A ", b"M4B ", b"M4P ", b"F4A ", b"F4B "}
        if brands & audio_brands:
            return _result(valid=True, media_type="audio", mime_type="audio/mp4", codec="m4a-container")
        if b"qt  " in brands:
            return _result(valid=True, media_type="video", mime_type="video/quicktime", codec="mov-container")
        video_brands = {
            b"isom", b"iso2", b"iso4", b"iso5", b"iso6", b"mp41", b"mp42",
            b"avc1", b"hvc1", b"hev1", b"M4V ", b"dash", b"3gp4", b"3gp5",
        }
        if brands & video_brands:
            return _result(valid=True, media_type="video", mime_type="video/mp4", codec="mp4-container")

    if header.startswith(b"\x1aE\xdf\xa3"):
        if b"webm" in header[:MAX_SIGNATURE_BYTES].lower():
            return _result(valid=True, media_type="video", mime_type="video/webm", codec="webm-container")
        return _result(valid=False, error="contentor_ebml_nao_suportado")

    if header.startswith(b"OggS"):
        if b"OpusHead" in header:
            return _result(valid=True, media_type="audio", mime_type="audio/ogg", codec="opus")
        if b"\x01vorbis" in header:
            return _result(valid=True, media_type="audio", mime_type="audio/ogg", codec="vorbis")
        return _result(valid=False, error="codec_ogg_nao_suportado")

    # ID3 only identifies a tag. Require a valid MPEG audio frame later in the
    # header window so arbitrary files beginning with "ID3" are rejected.
    if _looks_like_mp3_frame(header) or (header.startswith(b"ID3") and _contains_mp3_frame(header[10:])):
        return _result(valid=True, media_type="audio", mime_type="audio/mpeg", codec="mp3")

    if _looks_like_aac_adts(header):
        return _result(valid=True, media_type="audio", mime_type="audio/aac", codec="aac")

    return _result(valid=False, error="formato_nao_suportado")


def _looks_like_aac_adts(header: bytes) -> bool:
    return len(header) >= 7 and header[0] == 0xFF and (header[1] & 0xF6) == 0xF0


def _looks_like_mp3_frame(header: bytes) -> bool:
    if len(header) < 4 or header[0] != 0xFF or (header[1] & 0xE0) != 0xE0:
        return False
    version = (header[1] >> 3) & 0x03
    layer = (header[1] >> 1) & 0x03
    bitrate_index = (header[2] >> 4) & 0x0F
    return version != 0x01 and layer != 0 and bitrate_index not in {0, 0x0F}


def _contains_mp3_frame(header: bytes) -> bool:
    return any(_looks_like_mp3_frame(header[index:index + 4]) for index in range(max(0, len(header) - 3)))


def validate_media_file(path: str | Path, expected_type: str | None = None) -> dict[str, Any]:
    """Validate a nonempty file, its signature, stream and codec via ffprobe."""
    media_path = Path(path)
    try:
        if not media_path.is_file() or media_path.stat().st_size <= 0:
            return _result(valid=False, error="ficheiro_vazio")
        with media_path.open("rb") as source:
            signature = detect_media_signature(source.read(MAX_SIGNATURE_BYTES))
    except OSError:
        return _result(valid=False, error="ficheiro_ilegivel")

    if not signature["valido"]:
        return signature
    if expected_type and signature["tipo"] != expected_type:
        return _result(
            valid=False,
            media_type=signature["tipo"],
            mime_type=signature["mimeType"],
            codec=signature["codecDetetado"],
            error="tipo_de_media_nao_corresponde",
        )

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return _result(
            valid=False,
            media_type=signature["tipo"],
            mime_type=signature["mimeType"],
            codec=signature["codecDetetado"],
            error="verificador_de_codec_indisponivel",
        )

    try:
        probe = subprocess.run(
            [
                ffprobe, "-v", "error", "-show_entries",
                "format=duration:stream=codec_type,codec_name", "-of", "json", str(media_path),
            ],
            capture_output=True,
            text=True,
            timeout=12,
            check=True,
        )
        details = json.loads(probe.stdout)
    except (OSError, subprocess.SubprocessError, ValueError, json.JSONDecodeError):
        return _result(
            valid=False,
            media_type=signature["tipo"],
            mime_type=signature["mimeType"],
            codec=signature["codecDetetado"],
            error="ficheiro_corrompido_ou_codec_ilegivel",
            codec_supported=False,
        )

    streams = details.get("streams", []) if isinstance(details, dict) else []
    expected_stream = signature["tipo"]
    relevant = [stream for stream in streams if isinstance(stream, dict) and stream.get("codec_type") == expected_stream]
    if not relevant:
        return _result(
            valid=False,
            media_type=signature["tipo"],
            mime_type=signature["mimeType"],
            codec=signature["codecDetetado"],
            error="stream_de_media_ausente",
            codec_supported=False,
        )

    codec = str(relevant[0].get("codec_name") or "desconhecido").lower()
    supported_codecs = _AUDIO_CODECS if expected_stream == "audio" else _VIDEO_CODECS
    supported = codec in supported_codecs
    if not supported:
        return _result(
            valid=False,
            media_type=signature["tipo"],
            mime_type=signature["mimeType"],
            codec=codec,
            error="codec_nao_suportado",
            codec_supported=False,
        )

    return _result(
        valid=True,
        media_type=signature["tipo"],
        mime_type=signature["mimeType"],
        codec=codec,
        codec_supported=True,
    )
