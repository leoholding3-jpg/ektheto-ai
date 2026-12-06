"""Encrypt legacy investigation text columns using DATA_ENCRYPTION_KEY.

Run once after setting DATABASE_URL and DATA_ENCRYPTION_KEY. Review counts
first; pass --apply to modify the database. Take a database backup beforehand.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from backend.app.database import SessionLocal
from backend.app.models import Evidence, Investigation, Review


FIELDS = {
    Investigation: ("title", "summary", "jurisdiction"),
    Evidence: ("value", "source_url", "source_name"),
    Review: ("rationale", "reviewer"),
}

parser = argparse.ArgumentParser(description="Encrypt legacy investigation data")
parser.add_argument("--apply", action="store_true", help="Write encrypted values (make a backup first)")
args = parser.parse_args()

db = SessionLocal()
try:
    pending = []
    for model, names in FIELDS.items():
        for row in db.scalars(select(model)).all():
            for name in names:
                value = getattr(row, name)
                if isinstance(value, str) and not value.startswith("enc:v1:"):
                    pending.append((row, name, value))
    print(f"Found {len(pending)} plaintext field(s) across existing records.")
    if args.apply:
        for row, name, value in pending:
            setattr(row, name, value)
            flag_modified(row, name)
        db.commit()
        print("Encrypted legacy fields. Verify the application with the same key before removing backups.")
    else:
        print("Dry run only. Back up the database, then rerun with --apply to encrypt these fields.")
finally:
    db.close()
