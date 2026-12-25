import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app import backup
from app.config import Settings

NOW = datetime(2026, 12, 25, 4, 10, 31, tzinfo=UTC)


@pytest.fixture
def database(tmp_path: Path) -> Path:
    path = tmp_path / "live.db"
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE t (x)")
    db.execute("INSERT INTO t VALUES ('4.10')")
    db.commit()
    db.close()
    return path


def test_backup_copies_the_data_and_never_overwrites(database: Path, tmp_path: Path) -> None:
    target = backup.backup(database, tmp_path / "copies", NOW)

    assert target.name == "econbrief-20261225T041031Z.db"
    copy = sqlite3.connect(target)
    assert copy.execute("SELECT x FROM t").fetchall() == [("4.10",)]
    copy.close()
    with pytest.raises(FileExistsError):
        backup.backup(database, tmp_path / "copies", NOW)


def test_missing_database(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        backup.backup(tmp_path / "none.db", tmp_path, NOW)


def test_command(
    database: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    url = f"sqlite:///{database.as_posix()}"
    monkeypatch.setattr(backup, "get_settings", lambda: Settings(database_url=url))
    assert backup.main(["--to", str(tmp_path / "out")]) == 0
    assert "Backed up to" in capsys.readouterr().out
    monkeypatch.setattr(backup, "get_settings", lambda: Settings(database_url="postgresql://h/d"))
    with pytest.raises(SystemExit):
        backup.main([])
