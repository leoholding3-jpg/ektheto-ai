from pathlib import Path
from unittest.mock import patch

from backend.app.media_validation import detect_media_signature, validate_media_file


def test_recognizes_supported_container_signatures():
    samples = [
        (b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isom", "video", "video/mp4"),
        (b"\x00\x00\x00\x18ftypqt  \x00\x00\x02\x00qt  ", "video", "video/quicktime"),
        (b"\x00\x00\x00\x18ftypM4A \x00\x00\x02\x00M4A ", "audio", "audio/mp4"),
        (b"\x1aE\xdf\xa3\x00\x00\x00\x00webm", "video", "video/webm"),
        (b"RIFF\x00\x00\x00\x00AVI ", "video", "video/x-msvideo"),
        (b"RIFF\x00\x00\x00\x00WAVE", "audio", "audio/wav"),
        (b"OggS\x00\x00OpusHead", "audio", "audio/ogg"),
        (b"OggS\x00\x00\x01vorbis", "audio", "audio/ogg"),
        (b"ID3\x04\x00\x00\x00\x00\x00\x00\xff\xfb\x90\x64", "audio", "audio/mpeg"),
        (b"\xff\xf1\x50\x80\x00\xff\xfc", "audio", "audio/aac"),
    ]
    for content, expected_type, expected_mime in samples:
        result = detect_media_signature(content)
        assert result["valido"] is True
        assert result["tipo"] == expected_type
        assert result["mimeType"] == expected_mime


def test_rejects_text_renamed_as_mp4_and_empty_content():
    assert detect_media_signature(b"This is a text file, not an MP4")["erro"] == "formato_nao_suportado"
    assert detect_media_signature(b"")["erro"] == "ficheiro_vazio"


def test_rejects_id3_tag_without_an_mp3_frame():
    result = detect_media_signature(b"ID3\x04\x00\x00\x00\x00\x00\x00only a tag")
    assert result["valido"] is False


def test_validation_rejects_empty_and_mismatched_media():
    paths = [Path(".test-temp") / f"media-validation-{name}" for name in ("empty.mp4", "notes.mp4", "misnamed.mp4")]
    try:
        paths[0].write_bytes(b"")
        assert validate_media_file(paths[0])["erro"] == "ficheiro_vazio"

        paths[1].write_bytes(b"plain text")
        assert validate_media_file(paths[1])["erro"] == "formato_nao_suportado"

        paths[2].write_bytes(b"RIFF\x00\x00\x00\x00WAVE")
        assert validate_media_file(paths[2], expected_type="video")["erro"] == "tipo_de_media_nao_corresponde"
    finally:
        for path in paths:
            path.unlink(missing_ok=True)


def test_validation_reports_missing_ffprobe_instead_of_accepting_signature_only():
    fake_mp4 = Path(".test-temp") / "media-validation-video.mp4"
    try:
        fake_mp4.write_bytes(b"\x00\x00\x00\x18ftypisom\x00\x00\x02\x00isom")
        with patch("backend.app.media_validation.shutil.which", return_value=None):
            result = validate_media_file(fake_mp4, expected_type="video")
        assert result["valido"] is False
        assert result["erro"] == "verificador_de_codec_indisponivel"
    finally:
        fake_mp4.unlink(missing_ok=True)
