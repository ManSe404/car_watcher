"""The reply shapes the extension compiles against are the ones the models define."""

from __future__ import annotations

from pathlib import Path

import pytest

from carwatch import contract
from carwatch.models import RunProgress, WorkStatus

GENERATED = Path(__file__).resolve().parents[2] / "extension" / "lib" / "generated" / "replies.ts"


def test_the_committed_typescript_matches_the_models() -> None:
    assert GENERATED.read_text(encoding="utf-8") == contract.typescript(), (
        "the reply models changed: run `make types` and commit extension/lib/generated/replies.ts"
    )


def test_every_field_of_a_reply_is_in_its_interface() -> None:
    text = contract.typescript()
    for model in (RunProgress, WorkStatus):
        body = text.split(f"export interface {model.__name__} {{")[1].split("}")[0]
        assert [line.split(":")[0].strip() for line in body.strip().splitlines()] == list(model.model_fields)


def test_an_unknown_field_type_stops_the_generator() -> None:
    with pytest.raises(TypeError, match="no TypeScript type"):
        contract._ts(bytes)
