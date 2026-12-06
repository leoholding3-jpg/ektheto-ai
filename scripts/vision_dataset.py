#!/usr/bin/env python3
"""Create and validate Ektheto Vision image annotation records."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DEFAULT_MANIFEST = ROOT / "data" / "vision-dataset" / "manifest.jsonl"
LABELS = {"camera_original", "ai_generated", "ai_edited", "uncertain"}
SOURCE_TYPES = {"user_submitted", "licensed_dataset", "commissioned", "other_authorized"}
TRANSFORMATION_KINDS = {
    "ai_generation", "ai_edit", "retouch", "resize", "recompression",
    "messaging_export", "other",
}


def _is_allowed(value: Any, values: set[str]) -> bool:
    return isinstance(value, str) and value in values


def _identifier(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def _validate_record(record: Any, line_number: int | None = None) -> list[str]:
    where = f"line {line_number}: " if line_number is not None else ""
    errors: list[str] = []
    if not isinstance(record, dict):
        return [f"{where}record must be a JSON object"]
    required = {
        "id", "file_sha256", "source_group_id", "label", "label_confidence",
        "source_type", "usage_authorized", "transformations", "reviewers", "split",
    }
    missing = required - record.keys()
    extra = record.keys() - (required | {"consent_reference", "created_at"})
    if missing:
        errors.append(f"{where}missing fields: {', '.join(sorted(missing))}")
    if extra:
        errors.append(f"{where}unexpected fields: {', '.join(sorted(extra))}")

    for name in ("id", "source_group_id"):
        value = record.get(name)
        if not isinstance(value, str) or not 8 <= len(value) <= 80:
            errors.append(f"{where}{name} must be a string of 8 to 80 characters")
    file_hash = record.get("file_sha256")
    if not isinstance(file_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", file_hash):
        errors.append(f"{where}file_sha256 must be a lowercase SHA-256 hex digest")
    if not _is_allowed(record.get("label"), LABELS):
        errors.append(f"{where}label must be one of: {', '.join(sorted(LABELS))}")
    confidence = record.get("label_confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
        errors.append(f"{where}label_confidence must be between 0 and 1")
    if not _is_allowed(record.get("source_type"), SOURCE_TYPES):
        errors.append(f"{where}source_type is invalid")
    if record.get("source_type") == "user_submitted" and not record.get("consent_reference"):
        errors.append(f"{where}user-submitted records require a consent_reference")
    if record.get("usage_authorized") is not True:
        errors.append(f"{where}usage_authorized must be true before registration")
    consent_ref = record.get("consent_reference")
    if consent_ref is not None and (not isinstance(consent_ref, str) or len(consent_ref) > 120):
        errors.append(f"{where}consent_reference must be a string of at most 120 characters")

    transformations = record.get("transformations")
    if not isinstance(transformations, list) or len(transformations) > 20:
        errors.append(f"{where}transformations must be an array with at most 20 items")
    else:
        for index, item in enumerate(transformations):
            valid = (
                isinstance(item, dict)
                and set(item) == {"kind", "tool", "known"}
                and _is_allowed(item.get("kind"), TRANSFORMATION_KINDS)
                and isinstance(item.get("tool"), str)
                and len(item["tool"]) <= 120
                and type(item.get("known")) is bool
            )
            if not valid:
                errors.append(f"{where}transformations[{index}] is invalid")

    reviewers = record.get("reviewers")
    if not isinstance(reviewers, list) or not 1 <= len(reviewers) <= 10:
        errors.append(f"{where}reviewers must contain between 1 and 10 items")
    else:
        for index, item in enumerate(reviewers):
            valid = (
                isinstance(item, dict)
                and set(item) <= {"reviewer_id", "label", "reviewed_at", "evidence_note"}
                and {"reviewer_id", "label", "reviewed_at"} <= set(item)
                and isinstance(item.get("reviewer_id"), str)
                and 4 <= len(item["reviewer_id"]) <= 80
                and _is_allowed(item.get("label"), LABELS)
                and isinstance(item.get("reviewed_at"), str)
            )
            if not valid:
                errors.append(f"{where}reviewers[{index}] is invalid")
                continue
            try:
                datetime.fromisoformat(item["reviewed_at"].replace("Z", "+00:00"))
            except ValueError:
                errors.append(f"{where}reviewers[{index}].reviewed_at must be ISO 8601")
            note = item.get("evidence_note")
            if note is not None and (not isinstance(note, str) or len(note) > 1000):
                errors.append(f"{where}reviewers[{index}].evidence_note is too long")
    if not _is_allowed(record.get("split"), {"train", "validation", "test", "unassigned"}):
        errors.append(f"{where}split is invalid")
    created_at = record.get("created_at")
    if created_at is not None:
        if not isinstance(created_at, str):
            errors.append(f"{where}created_at must be ISO 8601")
        else:
            try:
                datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            except ValueError:
                errors.append(f"{where}created_at must be ISO 8601")
    return errors


def _load_manifest(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    if not path.exists():
        return records, errors
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        return records, [f"cannot read manifest: {exc}"]
    ids: set[str] = set()
    hashes: set[str] = set()
    group_splits: dict[str, str] = {}
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            errors.append(f"line {line_number}: blank lines are not allowed")
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {line_number}: invalid JSON: {exc.msg}")
            continue
        errors.extend(_validate_record(record, line_number))
        if not isinstance(record, dict):
            continue
        record_id = record.get("id")
        digest = record.get("file_sha256")
        group = record.get("source_group_id")
        split = record.get("split")
        if isinstance(record_id, str):
            if record_id in ids:
                errors.append(f"line {line_number}: duplicate id {record_id}")
            ids.add(record_id)
        if isinstance(digest, str):
            if digest in hashes:
                errors.append(f"line {line_number}: duplicate file hash {digest}")
            hashes.add(digest)
        if isinstance(group, str) and split in {"train", "validation", "test"}:
            prior = group_splits.setdefault(group, split)
            if prior != split:
                errors.append(f"line {line_number}: source group {group} spans multiple splits")
        records.append(record)
    return records, errors


def _parse_transformation(value: str) -> dict[str, Any]:
    kind, separator, tool = value.partition("=")
    kind = kind.strip()
    tool = tool.strip()
    if not separator or kind not in TRANSFORMATION_KINDS or not tool or len(tool) > 120:
        raise argparse.ArgumentTypeError("use KIND=TOOL, for example ai_edit=Meta AI")
    return {"kind": kind, "tool": tool[:120], "known": True}


def command_register(args: argparse.Namespace) -> int:
    if not args.authorized_for_training:
        print("Registration refused: pass --authorized-for-training only when usage rights are documented.", file=sys.stderr)
        return 2
    image_path = args.image.expanduser().resolve()
    if not image_path.is_file():
        print("Image file not found.", file=sys.stderr)
        return 2
    if args.source_type == "user_submitted" and not args.consent_reference:
        print("A non-personal --consent-reference is required for user-submitted training data.", file=sys.stderr)
        return 2
    try:
        from backend.app.analyzer import validate_image
        from backend.app.provenance import inspect_image_provenance

        if image_path.stat().st_size > 100 * 1024 * 1024:
            raise ValueError("size")
        image_bytes = image_path.read_bytes()
        validate_image(image_bytes)
        report = inspect_image_provenance(image_bytes)
    except (OSError, ValueError) as exc:
        print(f"Could not inspect image: {exc}", file=sys.stderr)
        return 2

    manifest = args.manifest.expanduser().resolve()
    existing, errors = _load_manifest(manifest)
    if errors:
        print("Manifest is invalid; fix it before appending:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 2
    digest = report["file"]["sha256"]
    if any(record["file_sha256"] == digest for record in existing):
        print("This exact file is already registered.", file=sys.stderr)
        return 2

    now = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    group_id = args.group_id or _identifier("src")
    record = {
        "id": _identifier("img"),
        "file_sha256": digest,
        "source_group_id": group_id,
        "label": args.label,
        "label_confidence": args.confidence,
        "source_type": args.source_type,
        "usage_authorized": True,
        "transformations": args.transformation,
        "reviewers": [{
            "reviewer_id": args.reviewer_id,
            "label": args.label,
            "reviewed_at": now,
            **({"evidence_note": args.evidence_note} if args.evidence_note else {}),
        }],
        "split": args.split,
        "created_at": now,
    }
    if args.consent_reference:
        record["consent_reference"] = args.consent_reference
    record_errors = _validate_record(record)
    if record_errors:
        for error in record_errors:
            print(error, file=sys.stderr)
        return 2

    try:
        manifest.parent.mkdir(parents=True, exist_ok=True)
        with manifest.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    except OSError as exc:
        print(f"Could not update manifest: {exc}", file=sys.stderr)
        return 2
    print(f"Registered {record['id']} in group {group_id}; file was read and hashed locally, not copied.")
    return 0


def command_validate(args: argparse.Namespace) -> int:
    records, errors = _load_manifest(args.manifest.expanduser().resolve())
    if errors:
        print("Manifest validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Manifest valid: {len(records)} record(s).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    group = commands.add_parser("new-group", help="create an ID shared by an original and its derivatives")
    group.set_defaults(func=lambda _args: print(_identifier("src")) or 0)

    register = commands.add_parser("register", help="hash and register an authorized image without copying it")
    register.add_argument("image", type=Path)
    register.add_argument("--label", choices=sorted(LABELS), required=True)
    register.add_argument("--source-type", choices=sorted(SOURCE_TYPES), required=True)
    register.add_argument("--reviewer-id", required=True)
    register.add_argument("--confidence", type=float, default=1.0)
    register.add_argument("--group-id", help="reuse this source group for related images")
    register.add_argument("--transformation", action="append", type=_parse_transformation, default=[])
    register.add_argument("--split", choices=["train", "validation", "test", "unassigned"], default="unassigned")
    register.add_argument("--consent-reference")
    register.add_argument("--evidence-note")
    register.add_argument("--authorized-for-training", action="store_true")
    register.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    register.set_defaults(func=command_register)

    validate = commands.add_parser("validate", help="validate records and group split consistency")
    validate.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    validate.set_defaults(func=command_validate)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    return int(args.func(args) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
