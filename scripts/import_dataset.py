"""Import a challenge dataset ZIP archive into SQLite.

Usage:
  python scripts/import_dataset.py data/twiggy_genie_v1.zip
  python scripts/import_dataset.py data/twiggy_genie_v1.zip --reset
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import init_db, Session
from app.importer import import_zip


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/import_dataset.py <path-to-zip> [--reset]")
        raise SystemExit(1)
    archive = sys.argv[1]
    reset = "--reset" in sys.argv[2:]
    init_db()
    db = Session()
    try:
        summary = import_zip(db, archive, clear_existing=reset)
        print("Imported dataset:", summary)
    finally:
        db.close()


if __name__ == "__main__":
    main()
