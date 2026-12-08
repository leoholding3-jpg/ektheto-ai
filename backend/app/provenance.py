"""Local, non-destructive image provenance and metadata inspection."""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from io import BytesIO
from typing import Any

from PIL import Image, ExifTags, UnidentifiedImageError

from .analyzer import MAX_IMAGE_BYTES, SUPPORTED_IMAGE_FORMATS

_XMP_SAFE_FIELDS = {
    "CreatorTool": "software",
    "CreateDate": "created_at",
    "ModifyDate": "modified_at",
    "MetadataDate": "metadata_updated_at",
    "DigitalSourceType": "digital_source_type",
}
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_MAX_XMP_BYTES = 2 * 1024 * 1024
_MAX_IPTC_BYTES = 2 * 1024 * 1024
_IPTC_SAFE_FIELDS = {
    (2, 5): ("object_name", False),
    (2, 25): ("keywords", True),
    (2, 55): ("date_created", False),
    (2, 60): ("time_created", False),
    (2, 80): ("creator", False),
    (2, 85): ("creator_title", False),
    (2, 90): ("city", False),
    (2, 95): ("region", False),
    (2, 100): ("country_code", False),
    (2, 101): ("country", False),
    (2, 105): ("headline", False),
    (2, 110): ("credit", False),
    (2, 115): ("source", False),
    (2, 116): ("copyright", False),
    (2, 120): ("caption", False),
    (2, 122): ("writer", False),
}


def _safe_text(value: Any, limit: int = 160) -> str | None:
    if value is None:
        return None
    text = _CONTROL_CHARS.sub("", str(value)).strip()
    return text[:limit] or None


def _xmp_packet(data: bytes, image: Image.Image) -> bytes | None:
    for key in ("xmp", "XML:com.adobe.xmp", "xml:com.adobe.xmp"):
        candidate = image.info.get(key)
        if isinstance(candidate, str):
            return candidate.encode("utf-8", errors="replace")
        if isinstance(candidate, bytes):
            return candidate

    standard_signature = b"http://ns.adobe.com/xap/1.0/\x00"
    if not data.startswith(b"\xff\xd8"):
        return None
    offset = 2
    while offset < len(data):
        if data[offset] != 0xFF:
            offset += 1
            continue
        while offset < len(data) and data[offset] == 0xFF:
            offset += 1
        if offset >= len(data):
            break
        marker = data[offset]
        offset += 1
        if marker in {0xD9, 0xDA}:  # End of image or start of compressed data.
            break
        if marker == 0xD8 or 0xD0 <= marker <= 0xD7:
            continue
        if offset + 2 > len(data):
            break
        segment_length = int.from_bytes(data[offset : offset + 2], "big")
        if segment_length < 2 or offset + segment_length > len(data):
            break
        segment = data[offset + 2 : offset + segment_length]
        if marker == 0xE1 and segment.startswith(standard_signature):
            return segment[len(standard_signature) :]
        offset += segment_length
    return None


def _read_xmp(image: Image.Image, data: bytes) -> tuple[dict[str, str], bool]:
    packet = _xmp_packet(data, image)
    if packet is None:
        return {}, False
    if len(packet) > _MAX_XMP_BYTES:
        return {}, True
    try:
        root = ET.fromstring(packet)
    except (ET.ParseError, ValueError, TypeError):
        return {}, True
    result: dict[str, str] = {}
    for element in root.iter():
        name = element.tag.rsplit("}", 1)[-1]
        if name in _XMP_SAFE_FIELDS:
            text = _safe_text(" ".join(element.itertext()))
            if text:
                result[_XMP_SAFE_FIELDS[name]] = text
    for element in root.iter():
        for key, value in element.attrib.items():
            name = key.rsplit("}", 1)[-1]
            if name in _XMP_SAFE_FIELDS:
                text = _safe_text(value)
                if text:
                    result[_XMP_SAFE_FIELDS[name]] = text
    return result, True


def _iptc_resources(image: Image.Image) -> tuple[bytes | None, bool]:
    info = image.info
    resources = info.get("photoshop")
    if isinstance(resources, dict):
        packet = resources.get(0x0404, resources.get("1028"))
        if isinstance(packet, bytes):
            return packet, True
    packet = info.get("iptc")
    if isinstance(packet, bytes):
        return packet, True
    return None, "photoshop" in {str(key).lower() for key in info} or "iptc" in {str(key).lower() for key in info}


def _read_iptc(image: Image.Image) -> tuple[dict[str, Any], bool]:
    packet, present = _iptc_resources(image)
    if packet is None or len(packet) > _MAX_IPTC_BYTES:
        return {}, present

    datasets: list[tuple[int, int, bytes]] = []
    offset = 0
    utf8 = False
    while offset + 5 <= len(packet):
        if packet[offset] != 0x1C:
            offset += 1
            continue
        record, dataset = packet[offset + 1], packet[offset + 2]
        size = int.from_bytes(packet[offset + 3 : offset + 5], "big")
        offset += 5
        if size & 0x8000:
            count = size & 0x7FFF
            if count == 0 or count > 4 or offset + count > len(packet):
                return {}, True
            size = int.from_bytes(packet[offset : offset + count], "big")
            offset += count
        if size > _MAX_IPTC_BYTES or offset + size > len(packet):
            return {}, True
        value = packet[offset : offset + size]
        offset += size
        if (record, dataset) == (1, 90) and value == b"\x1b%G":
            utf8 = True
        datasets.append((record, dataset, value))

    fields: dict[str, Any] = {}
    for record, dataset, raw in datasets:
        spec = _IPTC_SAFE_FIELDS.get((record, dataset))
        if not spec:
            continue
        name, repeated = spec
        try:
            decoded = raw.decode("utf-8" if utf8 else "latin-1", errors="replace")
        except (LookupError, UnicodeError):
            continue
        value = _safe_text(decoded)
        if not value:
            continue
        if repeated:
            values = fields.setdefault(name, [])
            if len(values) < 20 and value not in values:
                values.append(value)
        else:
            fields.setdefault(name, value)
    return fields, present


def inspect_image_provenance(data: bytes) -> dict[str, Any]:
    """Return file facts and metadata observations without sending or storing media."""
    if not data:
        raise ValueError("empty")
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError("size")

    try:
        with Image.open(BytesIO(data)) as image:
            image_format = image.format
            if image_format not in SUPPORTED_IMAGE_FORMATS:
                raise ValueError("format")
            width, height = image.size
            if width <= 0 or height <= 0 or width * height > 50_000_000:
                raise ValueError("dimensions")

            exif = image.getexif()
            try:
                exif_ifd = exif.get_ifd(34665)
            except (KeyError, TypeError, AttributeError):
                exif_ifd = {}
            exif_names = {ExifTags.TAGS.get(tag, str(tag)) for tag in exif}
            exif_fields = {
                "camera_make": _safe_text(exif.get(271)),
                "camera_model": _safe_text(exif.get(272)),
                "software": _safe_text(exif.get(305)),
                "captured_at": _safe_text(exif.get(36867) or exif_ifd.get(36867) or exif.get(306)),
                "gps_data_present": bool(exif.get(34853)),
            }
            xmp_fields, xmp_present = _read_xmp(image, data)
            iptc_fields, iptc_present = _read_iptc(image)
    except ValueError:
        raise
    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        SyntaxError,
        TypeError,
        AttributeError,
    ) as exc:
        raise ValueError("invalid") from exc

    populated_exif = {key: value for key, value in exif_fields.items() if value not in (None, False)}
    return {
        "file": {
            "sha256": hashlib.sha256(data).hexdigest(),
            "format": image_format,
            "mime_type": SUPPORTED_IMAGE_FORMATS[image_format],
            "size_bytes": len(data),
            "width": width,
            "height": height,
        },
        "metadata": {
            "exif": {
                "status": "found" if populated_exif else "present_unparsed" if exif_names else "absent",
                "fields": populated_exif,
            },
            "xmp": {"status": "found" if xmp_fields else "present_unparsed" if xmp_present else "not_detected", "fields": xmp_fields},
            "iptc": {"status": "found" if iptc_fields else "present_unparsed" if iptc_present else "not_detected", "fields": iptc_fields},
            "c2pa": {"status": "not_checked"},
        },
        "interpretation": {
            "sha256": "Identifica exatamente estes bytes; não prova quem criou a imagem nem se ela é verdadeira.",
            "metadata": "Metadados podem ser removidos, editados ou copiados. Esta primeira leitura cobre campos EXIF e XMP selecionados; IPTC é apenas detetado, não totalmente interpretado. Ausência de um campo não prova que nunca existiu.",
            "c2pa": "A validação criptográfica de credenciais C2PA será adicionada numa fase seguinte; ainda não foi verificada.",
        },
    }
