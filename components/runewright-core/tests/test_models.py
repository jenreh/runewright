import asyncio
import json
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest
from pydantic import BaseModel
from pydantic_ai.exceptions import ModelAPIError, ModelHTTPError
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models import override_allow_model_requests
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


@pytest.mark.parametrize(("failures", "calls"), [(2, 3), (9, 3)])
def test_a_request_without_an_answer_is_sent_three_times(
    tmp_path, failures, calls
) -> None:
    """One timeout must not end a run of thousands of calls."""
    seen = []

    def answer(messages, info):
        seen.append(1)
        if len(seen) <= failures:
            raise ModelAPIError("fake", "Request timed out.")
        return ModelResponse(
            parts=[ToolCallPart(info.output_tools[0].name, {"word": "pump"})]
        )

    model = StructuredModel(FunctionModel(answer), "fake", CallStore(tmp_path / "c"))

    if failures < calls:
        assert _ask(model) == Answer(word="pump")
    else:
        with pytest.raises(ModelError, match="timed out"):
            _ask(model)
    assert len(seen) == calls


@pytest.fixture
def local_server() -> Iterator[tuple[str, list]]:
    """A server on this machine that keeps the requests and always answers "pump"."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = self.rfile.read(int(self.headers["Content-Length"]))
            seen.append((dict(self.headers), json.loads(body)))
            message = {"role": "assistant", "content": '{"word": "pump"}'}
            choice = {"index": 0, "finish_reason": "stop", "message": message}
            answer = {"id": "1", "object": "chat.completion", "created": 0}
            answer |= {"model": "gemma", "choices": [choice]}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(answer).encode())

        def log_message(self, *_args) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    with override_allow_model_requests(True):
        yield f"http://127.0.0.1:{server.server_port}/v1", seen
    server.shutdown()
    server.server_close()


def test_a_local_server_is_made_to_keep_to_the_schema(local_server, tmp_path) -> None:
    """It does not check the arguments of a tool call, so fields would be missing."""
    url, seen = local_server
    model = StructuredModel(*build_model("local", "gemma", url), CallStore(tmp_path))

    assert _ask(model) == Answer(word="pump")

    headers, body = seen[0]
    assert body["response_format"]["type"] == "json_schema"
    assert "tools" not in body
    # The server only limits the answer. The model has to see the schema too.
    assert '"word"' in str(body["messages"])
    # Without thinking, a small model leaves out most relations.
    assert "reasoning_effort" not in body
    # Requests wait for each other, and waiting counts.
    assert headers["x-stainless-read-timeout"] == "1800"


def test_a_local_model_sees_its_earlier_answer(local_server, tmp_path) -> None:
    url, seen = local_server
    model = StructuredModel(*build_model("local", "gemma", url), CallStore(tmp_path))

    asyncio.run(
        model.ask("Read.", "P-1", Answer, 0, [(Answer(word="valve"), "What else?")])
    )

    messages = [m for m in seen[0][1]["messages"] if m["role"] != "system"]
    assert [m["role"] for m in messages] == ["user", "assistant", "user"]
    assert json.loads(messages[1]["content"]) == {"word": "valve"}
    assert messages[2]["content"] == "What else?"
