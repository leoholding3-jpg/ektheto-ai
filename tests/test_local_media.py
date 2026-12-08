import hashlib
import sys
import types
from pathlib import Path
from unittest.mock import patch

import numpy as np

from backend.app.local_media import _download_pinned, _sha256_file, _video_duration, analyze_audio_local, local_model_status


class ChunkedFile:
    def __init__(self, contents):
        self.contents = contents
        self.offset = 0
        self.read_sizes = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self, size):
        self.read_sizes.append(size)
        block = self.contents[self.offset:self.offset + size]
        self.offset += len(block)
        return block


def test_sha256_file_reads_model_in_chunks():
    path = Path("model.onnx")
    contents = (b"ektheto-model-block" * 200_000) + b"tail"
    source = ChunkedFile(contents)

    with (
        patch.object(Path, "open", return_value=source),
        patch.object(Path, "read_bytes", side_effect=AssertionError("full-file read is not allowed")),
    ):
        assert _sha256_file(path) == hashlib.sha256(contents).hexdigest()
    assert source.read_sizes == [1024 * 1024, 1024 * 1024, 1024 * 1024, 1024 * 1024, 1024 * 1024]


def test_local_model_status_uses_streamed_checksum():
    from backend.app import local_media

    model_root = Path("models")
    image_contents = b"verified model"
    source = ChunkedFile(image_contents)

    with (
        patch.object(local_media, "local_cache_dir", return_value=model_root),
        patch.object(local_media, "IMAGE_MODEL_SHA256", hashlib.sha256(image_contents).hexdigest()),
        patch.object(Path, "is_file", autospec=True, side_effect=lambda path: path.name == "model.onnx" and path.parent.name == "detectra-v1"),
        patch.object(Path, "open", return_value=source),
        patch.object(Path, "read_bytes", side_effect=AssertionError("full-file read is not allowed")),
    ):
        status = local_model_status()

    assert status == {"image_model_cached": True, "audio_model_cached": False}


def test_local_model_status_fails_closed_when_cached_model_cannot_be_read():
    from backend.app import local_media

    model_root = Path("models")
    image_path = model_root / "detectra-v1" / "model.onnx"

    with (
        patch.object(local_media, "local_cache_dir", return_value=model_root),
        patch.object(Path, "is_file", autospec=True, side_effect=lambda path: path == image_path),
        patch.object(Path, "open", side_effect=PermissionError("cache is unreadable")),
    ):
        status = local_model_status()

    assert status == {"image_model_cached": False, "audio_model_cached": False}


def test_audio_cache_status_requires_checksums_for_every_model_file():
    from backend.app import local_media

    model_root = Path("models")
    checksums = {"model.onnx": "verified-hash", "model.onnx.data": ""}
    with (
        patch.object(local_media, "local_cache_dir", return_value=model_root),
        patch.object(local_media, "AUDIO_MODEL_SHA256", checksums),
        patch.object(Path, "is_file", autospec=True, side_effect=lambda path: path.parent.name == "spectra-aasist3"),
        patch.object(local_media, "_sha256_file", return_value="verified-hash"),
    ):
        status = local_model_status()

    assert status == {"image_model_cached": False, "audio_model_cached": False}


def test_audio_analysis_reads_at_most_first_30_seconds():
    import io

    class AudioSource:
        samplerate = 16_000
        frames_requested = None

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self, *, frames, dtype, always_2d):
            self.frames_requested = frames
            assert frames == 30 * self.samplerate
            assert dtype == "float32"
            assert always_2d is True
            return np.zeros((frames, 1), dtype=np.float32)

    source = AudioSource()
    soundfile = types.SimpleNamespace(SoundFile=lambda _audio: source)
    librosa = types.SimpleNamespace()

    class Session:
        def get_inputs(self):
            return [types.SimpleNamespace(name="audio")]

        def run(self, _outputs, _inputs):
            return [np.array([[0.0, 1.0]], dtype=np.float32)]

    with (
        patch.dict(sys.modules, {"soundfile": soundfile, "librosa": librosa}),
        patch("backend.app.local_media._audio_session", return_value=Session()),
    ):
        result = analyze_audio_local(b"audio-bytes", "long.wav")

    assert source.frames_requested == 480_000
    assert result["segments_analyzed"] == 8


def test_video_duration_rejects_clips_longer_than_one_minute():
    from backend.app.media_deepfake import MediaDeepfakeError

    response = types.SimpleNamespace(stdout="60.1")
    with patch("backend.app.local_media.subprocess.run", return_value=response) as probe:
        try:
            _video_duration(Path("clip.mp4"))
        except MediaDeepfakeError as exc:
            assert exc.status_code == 422
            assert exc.detail == "video_too_long"
        else:
            raise AssertionError("long video should be rejected")

    assert probe.call_args.args[0][0] == "ffprobe"


def test_video_duration_accepts_exactly_one_minute():
    response = types.SimpleNamespace(stdout="60.0")
    with patch("backend.app.local_media.subprocess.run", return_value=response):
        assert _video_duration(Path("clip.mp4")) == 60.0


def test_audio_model_without_checksum_fails_before_network_request():
    from backend.app.local_media import AUDIO_MODEL_ID, AUDIO_MODEL_REVISION
    from backend.app.media_deepfake import MediaDeepfakeError

    with patch("backend.app.local_media.urllib.request.urlopen") as download:
        try:
            _download_pinned(
                AUDIO_MODEL_ID,
                AUDIO_MODEL_REVISION,
                "models/spectra_aasist3_onnx_int8/model.onnx",
                Path("model-cache/spectra-aasist3/model.onnx"),
            )
        except MediaDeepfakeError as exc:
            assert exc.status_code == 503
            assert exc.detail == "local_model_checksum_unavailable"
        else:
            raise AssertionError("model without a verified checksum should fail closed")

    download.assert_not_called()


def test_invalid_cached_image_model_is_removed_before_redownload():
    from backend.app.local_media import IMAGE_MODEL_ID, IMAGE_MODEL_REVISION
    from backend.app.media_deepfake import MediaDeepfakeError

    cached_model = Path("model-cache/detectra-v1/model.onnx")
    with (
        patch.object(Path, "is_file", autospec=True, side_effect=lambda path: path == cached_model),
        patch.object(Path, "mkdir", autospec=True),
        patch.object(Path, "unlink", autospec=True) as unlink,
        patch("backend.app.local_media._sha256_file", return_value="untrusted-hash"),
        patch("backend.app.local_media.urllib.request.urlopen", side_effect=OSError("offline")) as download,
    ):
        try:
            _download_pinned(
                IMAGE_MODEL_ID,
                IMAGE_MODEL_REVISION,
                "onnx/model.onnx",
                cached_model,
            )
        except MediaDeepfakeError as exc:
            assert exc.status_code == 503
            assert exc.detail == "local_model_download_failed"
        else:
            raise AssertionError("an invalid cached model must not be reused")

    assert unlink.call_args_list[0].args[0] == cached_model
    download.assert_called_once()
