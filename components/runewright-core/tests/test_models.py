import asyncio
import json
from collections.abc import Iterator
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from typing import NoReturn, override

import pytest
from pydantic import BaseModel
from pydantic_ai.exceptions import ModelAPIError, ModelHTTPError
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models import override_allow_model_requests
from pydantic_ai.models.bedrock import BedrockConverseModel
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.bedrock import BedrockProvider
from pydantic_ai.providers.openai_compatible import OpenAICompatibleProvider
from pydantic_ai.usage import RequestUsage
from runewright.models import (
    CallStore,
    ModelError,
    Price,
    StructuredModel,
    build_model,
    price_of,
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


def test_the_local_profile_refuses_the_cloud_of_ollama() -> None:
    """The server on this computer passes these models on to ollama.com."""
    with pytest.raises(ModelError, match="runs in the cloud"):
        build_model("local", "gemma4:cloud", "http://localhost:11434/v1")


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

    assert not isinstance(model, str)
    assert model.model_name == "gemma"
    assert name == f"gemma@{url}"


def test_a_refusal_of_the_service_is_one_readable_line(tmp_path) -> None:
    def refuse(messages, info) -> NoReturn:
        body = {"error": {"message": "Your credit is too low."}, "request_id": "r1"}
        raise ModelHTTPError(400, "m", body)

    model = StructuredModel(FunctionModel(refuse), "m", CallStore(tmp_path))

    with pytest.raises(ModelError) as caught:
        asyncio.run(model.ask("do", "text", Answer, 0))

    assert str(caught.value) == "m: HTTP 400: Your credit is too low."


def test_a_missing_key_is_a_problem_of_the_model(monkeypatch, tmp_path) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    model = StructuredModel(*build_model("cloud"), CallStore(tmp_path))

    with pytest.raises(ModelError, match="Set the `ANTHROPIC_API_KEY`"):
        _ask(model)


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


# ── Cost ───────────────────────────────────────────────────────────────────


def _paid(word: object):
    """A model of Anthropic that takes 1,000 tokens and gives back 200."""

    def answer(messages, info):
        return ModelResponse(
            parts=[ToolCallPart(info.output_tools[0].name, {"word": word})],
            usage=RequestUsage(input_tokens=1_000, output_tokens=200),
            model_name="claude-haiku-5-5",
            provider_name="anthropic",
        )

    return FunctionModel(answer, model_name="claude-haiku-5-5")


ONE_CALL = price_of("anthropic:claude-haiku-5-5", 1_000, 200)


def test_the_price_is_the_list_price_of_the_model() -> None:
    assert ONE_CALL > 0
    assert price_of("anthropic:claude-haiku-5-5", 2_000, 400) == 2 * ONE_CALL


def test_a_model_without_a_list_price_costs_nothing() -> None:
    assert price_of("gemma@http://127.0.0.1:1234/v1", 1_000, 200) == 0


def test_a_call_tells_what_it_cost_and_a_stored_answer_is_free(tmp_path) -> None:
    costs: list[Decimal] = []
    model = StructuredModel(
        _paid("pump"), "m", CallStore(tmp_path), on_cost=costs.append
    )

    _ask(model)
    _ask(model)

    assert costs == [ONE_CALL]


def test_an_invalid_answer_is_paid_too(tmp_path) -> None:
    costs: list[Decimal] = []
    model = StructuredModel(_paid(5), "m", CallStore(tmp_path), on_cost=costs.append)

    assert _ask(model) is None

    # It was asked twice.
    assert sum(costs) == 2 * ONE_CALL


def test_an_earlier_answer_is_not_paid_again(tmp_path) -> None:
    costs: list[Decimal] = []
    model = StructuredModel(
        _paid("pump"), "m", CallStore(tmp_path), on_cost=costs.append
    )

    asyncio.run(
        model.ask("Read.", "P-1", Answer, 0, [(Answer(word="valve"), "What else?")])
    )

    assert costs == [ONE_CALL]


def test_a_price_of_your_own_replaces_the_list_price(tmp_path) -> None:
    costs: list[Decimal] = []
    price = Price(input=Decimal(100), output=Decimal(500))
    model = StructuredModel(
        _paid("pump"), "m", CallStore(tmp_path), on_cost=costs.append, price=price
    )

    _ask(model)

    assert costs == [Decimal("0.2")]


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
            answer: dict[str, object] = {
                "id": "1",
                "object": "chat.completion",
                "created": 0,
                "model": "gemma",
                "choices": [choice],
            }
            answer["usage"] = {
                "prompt_tokens": 1_000,
                "completion_tokens": 200,
                "total_tokens": 1_200,
            }
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(answer).encode())

        @override
        def log_message(self, format: str, *args: object) -> None:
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


@pytest.mark.parametrize(
    ("price", "expected"),
    [(None, []), (Price(input=Decimal(1), output=Decimal(5)), [Decimal("0.002")])],
)
def test_an_own_model_only_costs_what_you_have_set(
    local_server, tmp_path, price, expected
) -> None:
    costs: list[Decimal] = []
    url, _ = local_server
    # The name of a hosted model must not bring its list price.
    chosen = build_model("local", "gpt-5-mini", url)
    model = StructuredModel(
        *chosen, CallStore(tmp_path), on_cost=costs.append, price=price
    )

    _ask(model)

    assert costs == expected


def test_a_hosted_service_is_not_treated_like_an_own_server(
    local_server, tmp_path
) -> None:
    """It takes a tool call, and an answer that takes half an hour never comes."""
    url, seen = local_server
    provider = OpenAICompatibleProvider("compatible", base_url=url, api_key="none")
    model = StructuredModel(
        OpenAIChatModel("gemma", provider=provider), "m", CallStore(tmp_path)
    )

    _ask(model)

    headers, body = seen[0]
    assert "tools" in body
    assert headers["x-stainless-read-timeout"] == "120"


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


def test_a_price_of_zero_is_a_price_too(tmp_path) -> None:
    costs: list[Decimal] = []
    free = Price(input=Decimal(0), output=Decimal(0))
    model = StructuredModel(
        _paid("pump"), "m", CallStore(tmp_path), on_cost=costs.append, price=free
    )

    _ask(model)

    assert costs == []


NEMOTRON = "nvidia.nemotron-nano-3-30b"


@pytest.fixture
def bedrock() -> Iterator[tuple[BedrockConverseModel, list]]:
    """Nemotron on a stand-in for Bedrock that keeps the requests."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = self.rfile.read(int(self.headers["Content-Length"]))
            seen.append((self.path, json.loads(body)))
            message = {"role": "assistant", "content": [{"text": '{"word": "pump"}'}]}
            answer = {
                "output": {"message": message},
                "stopReason": "end_turn",
                "usage": {
                    "inputTokens": 1_000_000,
                    "outputTokens": 1_000_000,
                    "totalTokens": 2_000_000,
                },
                "metrics": {"latencyMs": 1},
            }
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(answer).encode())

        @override
        def log_message(self, format: str, *args: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    # The library sends an API key only over HTTPS, so this signs in another way.
    provider = BedrockProvider(
        aws_access_key_id="not-a-key",
        aws_secret_access_key="not-a-key",
        region_name="eu-central-1",
        base_url=f"http://127.0.0.1:{server.server_port}",
    )
    with override_allow_model_requests(True):
        yield BedrockConverseModel(NEMOTRON, provider=provider), seen
    server.shutdown()
    server.server_close()


@pytest.mark.filterwarnings("error")
def test_nemotron_is_made_to_keep_to_the_schema(bedrock, tmp_path) -> None:
    """Bedrock cannot make it call a tool, so it could answer with plain text."""
    connected, seen = bedrock
    costs: list[Decimal] = []
    name = f"aws-bedrock:{NEMOTRON}@eu-central-1"
    model = StructuredModel(connected, name, CallStore(tmp_path), on_cost=costs.append)

    assert _ask(model) == Answer(word="pump")

    path, body = seen[0]
    assert NEMOTRON in path
    assert body["outputConfig"]["textFormat"]["type"] == "json_schema"
    assert "toolConfig" not in body
    assert costs == [Decimal("0.30")]


def test_nemotron_sees_its_earlier_answer(bedrock, tmp_path) -> None:
    connected, seen = bedrock
    model = StructuredModel(connected, "m", CallStore(tmp_path))

    asyncio.run(
        model.ask("Read.", "P-1", Answer, 0, [(Answer(word="valve"), "What else?")])
    )

    _, body = seen[0]
    assert "toolConfig" not in body
    asked, answered, again = body["messages"]
    assert asked["content"] == [{"text": "P-1"}]
    assert json.loads(answered["content"][0]["text"]) == {"word": "valve"}
    assert again["content"] == [{"text": "What else?"}]
