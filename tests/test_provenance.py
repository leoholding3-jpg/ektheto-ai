import hashlib
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image, PngImagePlugin

from backend.app.main import app
from backend.app.provenance import inspect_image_provenance


client = TestClient(app)


def make_jpeg(exif: dict[int, str] | None = None) -> bytes:
    output = BytesIO()
    image = Image.new("RGB", (32, 24), color=(20, 40, 60))
    tags = image.getexif()
    for tag, value in (exif or {}).items():
        tags[tag] = value
    image.save(output, format="JPEG", exif=tags)
    return output.getvalue()


def make_jpeg_with_iptc() -> bytes:
    jpeg = make_jpeg()

    def dataset(record: int, number: int, value: bytes) -> bytes:
        return b"\x1c" + bytes((record, number)) + len(value).to_bytes(2, "big") + value

    iptc = b"".join([
        dataset(1, 90, b"\x1b%G"),
        dataset(2, 80, "T\u00e9st Creator".encode("utf-8")),
        dataset(2, 25, "\u00c1frica".encode("utf-8")),
        dataset(2, 120, "Legenda de teste".encode("utf-8")),
    ])
    resource = b"8BIM\x04\x04\x00\x00" + len(iptc).to_bytes(4, "big") + iptc
    if len(iptc) % 2:
        resource += b"\x00"
    payload = b"Photoshop 3.0\x00" + resource
    app13 = b"\xff\xed" + (len(payload) + 2).to_bytes(2, "big") + payload
    return jpeg[:2] + app13 + jpeg[2:]


def test_provenance_reports_file_hash_properties_and_missing_metadata():
    data = make_jpeg()

    report = inspect_image_provenance(data)

    assert report["file"] == {
        "sha256": hashlib.sha256(data).hexdigest(),
        "format": "JPEG",
        "mime_type": "image/jpeg",
        "size_bytes": len(data),
        "width": 32,
        "height": 24,
    }
    assert report["metadata"]["exif"]["status"] == "absent"
    assert report["metadata"]["xmp"]["status"] == "not_detected"
    assert report["metadata"]["iptc"]["status"] == "not_detected"
    assert report["metadata"]["c2pa"]["status"] == "not_checked"


def test_provenance_extracts_selected_exif_without_gps_coordinates():
    data = make_jpeg({271: "Camera maker", 272: "Camera model", 305: "Image editor"})

    report = inspect_image_provenance(data)

    assert report["metadata"]["exif"]["status"] == "found"
    assert report["metadata"]["exif"]["fields"] == {
        "camera_make": "Camera maker",
        "camera_model": "Camera model",
        "software": "Image editor",
    }
    assert "gps_coordinates" not in report["metadata"]["exif"]["fields"]


def test_provenance_does_not_call_unparsed_exif_tags_absent():
    report = inspect_image_provenance(make_jpeg({270: "Unparsed description"}))

    assert report["metadata"]["exif"]["status"] == "present_unparsed"
    assert report["metadata"]["exif"]["fields"] == {}


def test_provenance_reads_standard_jpeg_xmp_fields():
    image = make_jpeg()
    packet = (
        b'<x:xmpmeta xmlns:x="adobe:ns:meta/" '
        b'xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" '
        b'xmlns:xmp="http://ns.adobe.com/xap/1.0/">'
        b'<rdf:RDF><rdf:Description xmp:CreatorTool="Meta AI" '
        b'xmp:ModifyDate="2026-11-29T20:00:00Z"/></rdf:RDF></x:xmpmeta>'
    )
    signature = b"http://ns.adobe.com/xap/1.0/\x00"
    payload = signature + packet
    segment = b"\xff\xe1" + (len(payload) + 2).to_bytes(2, "big") + payload
    data = image[:2] + segment + image[2:]

    report = inspect_image_provenance(data)

    assert report["metadata"]["xmp"]["status"] == "found"
    assert report["metadata"]["xmp"]["fields"] == {
        "software": "Meta AI",
        "modified_at": "2026-11-29T20:00:00Z",
    }


def test_provenance_reads_selected_iptc_iim_fields_from_jpeg_resource():
    report = inspect_image_provenance(make_jpeg_with_iptc())

    assert report["metadata"]["iptc"]["status"] == "found"
    assert report["metadata"]["iptc"]["fields"] == {
        "creator": "T\u00e9st Creator",
        "keywords": ["\u00c1frica"],
        "caption": "Legenda de teste",
    }


def test_provenance_reads_xmp_packet_from_png_text_chunk():
    output = BytesIO()
    png_info = PngImagePlugin.PngInfo()
    png_info.add_text(
        "XML:com.adobe.xmp",
        '<x:xmpmeta xmlns:x="adobe:ns:meta/" xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:xmp="http://ns.adobe.com/xap/1.0/"><rdf:RDF><rdf:Description xmp:CreatorTool="Local test"/></rdf:RDF></x:xmpmeta>',
    )
    Image.new("RGB", (12, 12), color=(4, 5, 6)).save(output, format="PNG", pnginfo=png_info)

    report = inspect_image_provenance(output.getvalue())
    assert report["metadata"]["xmp"] == {"status": "found", "fields": {"software": "Local test"}}


def test_metadata_inspection_endpoint_does_not_require_ai_provider():
    response = client.post(
        "/api/metadata/inspect",
        files={"file": ("sample.jpg", make_jpeg(), "image/jpeg")},
    )

    assert response.status_code == 200
    assert response.json()["metadata"]["c2pa"]["status"] == "not_checked"


def test_metadata_inspection_endpoint_returns_iptc_fields_for_the_uploaded_bytes():
    data = make_jpeg_with_iptc()
    response = client.post(
        "/api/metadata/inspect",
        files={"file": ("with-iptc.jpg", data, "image/jpeg")},
    )

    assert response.status_code == 200
    assert response.json()["file"]["sha256"] == hashlib.sha256(data).hexdigest()
    assert response.json()["metadata"]["iptc"]["fields"]["caption"] == "Legenda de teste"


def test_provenance_rejects_non_image_bytes():
    try:
        inspect_image_provenance(b"not an image")
    except ValueError as exc:
        assert str(exc) == "invalid"
    else:
        raise AssertionError("invalid image bytes must be rejected")
