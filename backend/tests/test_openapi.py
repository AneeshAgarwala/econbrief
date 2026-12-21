import json

import pytest

from app.openapi import main


def test_prints_schema_with_catalogue_paths(capsys: pytest.CaptureFixture[str]) -> None:
    main()

    schema = json.loads(capsys.readouterr().out)
    assert {"/themes", "/themes/{theme_id}", "/indicators/search"} <= set(schema["paths"])
