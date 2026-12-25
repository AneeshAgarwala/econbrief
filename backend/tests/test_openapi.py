import json

import pytest

from app.config import REPO_ROOT
from app.openapi import main


def test_prints_schema_with_catalogue_paths(capsys: pytest.CaptureFixture[str]) -> None:
    main()

    schema = json.loads(capsys.readouterr().out)
    assert {"/themes", "/themes/{theme_id}", "/indicators/search"} <= set(schema["paths"])


def test_committed_schema_is_current(capsys: pytest.CaptureFixture[str]) -> None:
    """The frontend's types come from this file. If this fails, run `pnpm gen:api`."""
    main()

    committed = (REPO_ROOT / "frontend" / "openapi.json").read_text(encoding="utf-8")
    assert json.loads(committed) == json.loads(capsys.readouterr().out)
