"""Create an Ektheto integration key and print it once.

Run from the project root after setting DATABASE_URL. Store the printed value
in the receiving application's secret manager; Ektheto stores only its hash.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.auth import create_api_client
from backend.app.config import get_settings
from backend.app.database import SessionLocal, create_database


parser = argparse.ArgumentParser(description="Create an Ektheto API integration key")
parser.add_argument("name", help="Integration name, for example newsroom-dashboard")
parser.add_argument(
    "--scopes",
    default="investigations:read,investigations:write,reviews:write,models:read",
    help="Comma-separated permissions",
)
args = parser.parse_args()

scopes = [scope.strip() for scope in args.scopes.split(",") if scope.strip()]

create_database()
db = SessionLocal()
try:
    client, secret = create_api_client(
        db,
        args.name,
        scopes,
        get_settings().founder_name,
    )
finally:
    db.close()

print(f"Created integration {client.name} ({client.id}).")
print("Copy this key now; it will not be shown again:")
print(secret)
