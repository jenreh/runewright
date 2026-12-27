import asyncio

import pytest
from pydantic import BaseModel
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.models.function import FunctionModel
from runewright.models import (
    CallStore,
    ModelError,
    StructuredModel,
    build_model,
)


class Answer(BaseModel):
    word: str


def _ask(model, text="P-1", run=0):
    return asyncio.run(model.ask("Read.", text, Answer, run))


def _model(fake, tmp_path):
    return StructuredModel(fake.model, "fake", CallStore(tmp_path / "cache"))


def test_returns_the_checked_answer(fake, tmp_path) -> None:
    fake.answers = {"P-1": {"word": "pump"}}

    assert _ask(_model(fake, tmp_path)) == Answer(word="pump")
    assert fake.calls == [("Read.", "P-1")]


def test_a_stored_call_is_not_repeated_but_each_run_is_asked(fake, tmp_path) -> None:
    fake.answers = {"P-1": {"word": "pump"}}
    model = _model(fake, tmp_path)

    _ask(model)
    _ask(model)
    assert len(fake.calls) == 1

    _ask(model, run=1)
    assert len(fake.calls) == 2


def test_an_invalid_answer_is_retried_once_and_then_failed(fake, tmp_path) -> None:
    fake.answers = {}
    model = _model(fake, tmp_path)

    assert _ask(model) is None
    assert len(fake.calls) == 2
    assert not list((tmp_path / "cache").glob("*.json"))


def test_cloud_is_the_default_profile() -> None:
    model, name = build_model("cloud")

    assert (model, name) == (
        "anthropic:claude-haiku-5-5",
        "anthropic:claude-haiku-5-5",
    )


def test_the_local_profile_only_accepts_allowed_addresses() -> None:
    with pytest.raises(ModelError, match="not an allowed address"):
        build_model("local", "gemma", "https://api.example.com/v1")


def test_the_local_profile_needs_a_model_and_an_address() -> None:
    with pytest.raises(ModelError, match="--base-url"):
        build_model("local", "gemma")


@pytest.mark.parametrize(
    ("url", "extra"),
    [
        ("http://127.0.0.1:1234/v1", ()),
        ("http://localhost:11434/v1", ()),
        ("http://models.internal/v1", ("models.internal",)),
    ],
)
def test_a_local_model_is_built_for_an_allowed_address(url, extra) -> None:
    model, name = build_model("local", "gemma", url, extra)

    assert model.model_name == "gemma"
    assert name == f"gemma@{url}"


def test_a_refusal_of_the_service_is_one_readable_line(tmp_path) -> None:
    def refuse(messages, info) -> None:
        body = {"error": {"message": "Your credit is too low."}, "request_id": "r1"}
        raise ModelHTTPError(400, "m", body)

    model = StructuredModel(FunctionModel(refuse), "m", CallStore(tmp_path))

    with pytest.raises(ModelError) as caught:
        asyncio.run(model.ask("do", "text", Answer, 0))

    assert str(caught.value) == "m: HTTP 400: Your credit is too low."
