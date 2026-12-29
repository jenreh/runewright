"""Calls through Pydantic AI.

A call that reads a document has no tools, and its answer must fit the schema.
"""

import hashlib
import json
from collections.abc import Callable, Collection, Sequence
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ValidationError
from pydantic_ai import Agent, capture_run_messages
from pydantic_ai.exceptions import (
    ModelAPIError,
    ModelHTTPError,
    UnexpectedModelBehavior,
    UserError,
)
from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)
from pydantic_ai.models import Model
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.output import NativeOutput
from pydantic_ai.providers.openai_compatible import OpenAICompatibleProvider
from pydantic_ai.usage import RequestUsage

from runewright.models.domain import (
    DEFAULT_MODEL,
    ModelError,
    Profile,
    check_local_address,
)
from runewright.models.repositories import CallStore

TIMEOUT = 120  # seconds, an answer of a small model takes less than one minute
# A small model thinks for about two minutes, and a local server answers one request
# after the other, so the others wait.
LOCAL_TIMEOUT = 1800
# A local server only limits its answer to the schema and does not show it.
SCHEMA = "Answer with JSON that fits this schema:\n\n{schema}"


def build_model(
    profile: Profile,
    model: str | None = None,
    base_url: str | None = None,
    allowed_hosts: Collection[str] = (),
) -> tuple[Model | str, str]:
    """Return the model of a profile and the name under which answers are stored."""
    if profile == "cloud":
        name = model or DEFAULT_MODEL
        return name, name
    if not model or not base_url:
        raise ModelError("the local profile needs --model and --base-url")
    check_local_address(base_url, allowed_hosts)
    # A local server asks for no key, but the client wants one.
    provider = OpenAICompatibleProvider("local", base_url=base_url, api_key="local")
    return OpenAIChatModel(model, provider=provider), f"{model}@{base_url}"


def price_of(name: str, input_tokens: int, output_tokens: int) -> Decimal:
    """Return the list price in dollars. A model without one, e.g., a local one, is 0."""
    provider, _, model = name.partition(":")
    usage = RequestUsage(input_tokens=input_tokens, output_tokens=output_tokens)
    answer = ModelResponse(
        parts=[], usage=usage, model_name=model or name, provider_name=provider
    )
    return _price(answer)


def _price(answer: ModelResponse) -> Decimal:
    try:
        return answer.cost().total_price
    except LookupError, ValueError:  # no list price, or an answer from the store
        return Decimal(0)


def _refusal(exc: ModelHTTPError) -> str:
    """Return what the service says, in one line."""
    body = exc.body
    error = body.get("error", body) if isinstance(body, dict) else None
    said = error.get("message") if isinstance(error, dict) else None
    return f"HTTP {exc.status_code}: {said or body}"


ANSWER_TOOL = "final_result"  # the name that Pydantic AI gives to an answer
ATTEMPTS = 3  # for a request that gets no answer


def _history(
    text: str, earlier: Sequence[tuple[BaseModel, str]], local: bool
) -> list[ModelMessage]:
    """Return the conversation up to the last of the *earlier* answers."""
    messages: list[ModelMessage] = []
    questions = [text, *(question for _, question in earlier)]
    for number, (answer, _) in enumerate(earlier):
        messages.append(ModelRequest(parts=[UserPromptPart(questions[number])]))
        if local:
            messages.append(ModelResponse(parts=[TextPart(answer.model_dump_json())]))
            continue
        id_ = f"answer_{number}"
        call = ToolCallPart(ANSWER_TOOL, answer.model_dump(), id_)
        messages += [
            ModelResponse(parts=[call]),
            ModelRequest(parts=[ToolReturnPart(ANSWER_TOOL, "Received.", id_)]),
        ]
    return messages


class StructuredModel:
    """Asks a model for an answer of a fixed form."""

    def __init__(
        self,
        model: Model | str,
        name: str,
        store: CallStore,
        *,
        on_cost: Callable[[Decimal], None] = lambda _: None,
    ) -> None:
        """Connect the model. *on_cost* gets the price of each call in dollars."""
        self.name = name
        self._on_cost = on_cost
        self._model = model
        self._store = store

    async def ask[T: BaseModel](  # noqa: PLR0917 - one call of a model
        self,
        instructions: str,
        text: str,
        output_type: type[T],
        run: int,
        earlier: Sequence[tuple[BaseModel, str]] = (),
    ) -> T | None:
        """Return the answer, or ``None`` if it is invalid twice.

        Each of the *earlier* answers comes with the question that follows it.
        """
        schema = output_type.model_json_schema()
        parts: list[Any] = [self.name, instructions, text, schema, run]
        if earlier:
            parts.append([[a.model_dump(), question] for a, question in earlier])
        key = hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()
        if (stored := self._store.get(key)) is not None:
            try:
                return output_type.model_validate_json(stored)
            except ValidationError:
                pass  # a damaged file is asked again
        # A local server checks its answer against a schema, but not a tool call.
        local = isinstance(self._model, OpenAIChatModel)
        agent = Agent(
            self._model,
            output_type=NativeOutput(output_type, template=SCHEMA)
            if local
            else output_type,
            retries=1,
            # A missing key is then an error of the call below.
            defer_model_check=True,
        )
        history = _history(text, earlier, local)
        for attempt in range(1, ATTEMPTS + 1):
            messages: list[ModelMessage] = []
            try:
                with capture_run_messages() as messages:
                    result = await agent.run(
                        earlier[-1][1] if earlier else text,
                        instructions=instructions,
                        message_history=history,
                        model_settings={"timeout": LOCAL_TIMEOUT if local else TIMEOUT},
                    )
                break
            except UnexpectedModelBehavior:
                return None
            except ModelHTTPError as exc:
                # Without the request id, the same refusal is shown only once.
                raise ModelError(f"{self.name}: {_refusal(exc)}") from exc
            except ModelAPIError as exc:  # no connection, or no answer in time
                if attempt == ATTEMPTS:
                    raise ModelError(f"{self.name}: {exc}") from exc
            except UserError as exc:
                raise ModelError(f"{self.name}: {exc}") from exc
            finally:
                # An answer that does not fit the schema is paid too.
                if not local:
                    self._pay(messages[len(history) :])
        self._store.put(key, result.output.model_dump_json())
        return result.output

    def _pay(self, messages: Sequence[ModelMessage]) -> None:
        if cost := sum(
            (_price(m) for m in messages if isinstance(m, ModelResponse)), Decimal(0)
        ):
            self._on_cost(cost)
