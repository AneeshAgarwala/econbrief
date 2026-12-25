"""Copy the database to a dated file, while it is in use if need be.

Revision history cannot be downloaded again, so keep copies on another disk or service.

Usage (from backend/):
    uv run python -m app.backup                 # to data/backups/
    uv run python -m app.backup --to D:/backups
"""

import argparse
import sqlite3
import sys
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.engine import make_url

from app.config import REPO_ROOT, get_settings


def backup(source: Path, folder: Path, now: datetime) -> Path:
    """Copy `source` with SQLite's online backup, then check the copy."""
    if not source.is_file():
        raise FileNotFoundError(f"No database at {source}")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"econbrief-{now:%Y%m%dT%H%M%SZ}.db"
    if target.exists():
        raise FileExistsError(f"{target} already exists")
    with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)
        result = dst.execute("PRAGMA integrity_check").fetchone()[0]
    if result != "ok":
        raise RuntimeError(f"The copy failed its integrity check: {result}")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Back up the EconBrief database.")
    parser.add_argument("--to", type=Path, default=REPO_ROOT / "data" / "backups", metavar="FOLDER")
    args = parser.parse_args(argv)
    url = make_url(get_settings().database_url)
    if url.get_backend_name() != "sqlite" or not url.database:
        parser.error("only a SQLite file can be backed up")
    print(f"Backed up to {backup(Path(url.database), args.to, datetime.now(UTC))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
