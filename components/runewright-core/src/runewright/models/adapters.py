"""Calls through Pydantic AI.

A call that reads a document has no tools, and its answer must fit the schema.
"""

import hashlib
import json
from collections.abc import Callable, Collection, Sequence
from decimal import Decimal
from typing import Any

from google.auth.exceptions import GoogleAuthError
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
from pydantic_ai.models.bedrock import BedrockConverseModel
from pydantic_ai.output import NativeOutput
from pydantic_ai.settings import ModelSettings
from pydantic_ai.usage import RequestUsage

from runewright.models.domain import (
    DEFAULT_MODEL,
    ModelError,
    ModelSpec,
    Price,
    Profile,
    check_local_model,
)
from runewright.models.providers import (
    TIMEOUT,
    LocalModel,
    answers_in_json,
    connect,
    price_name,
)
from runewright.models.repositories import CallStore

# A small model thinks for about two minutes, and a local server answers one request
# after the other, so the others wait.
LOCAL_TIMEOUT = 1800
# A server can limit the answer to the schema without showing it to the model.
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
    check_local_model(model, base_url, allowed_hosts)
    spec = ModelSpec(provider="compatible", model=model, address=base_url)
    return connect(spec, allowed_hosts), f"{model}@{base_url}"


def price_of(
    name: str, input_tokens: int, output_tokens: int, price: Price | None = None
) -> Decimal:
    """Return what a call costs in dollars.

    Without a *price*, the list price counts. A model that has none, e.g., a local one,
    costs nothing.
    """
    usage = RequestUsage(input_tokens=input_tokens, output_tokens=output_tokens)
    return _cost(name, usage, price) or Decimal(0)


def list_price(name: str) -> Price | None:
    """Return the list price of a model for short requests, or ``None``."""
    # A long request can cost more for each token, so this asks for a short one.
    reading = _cost(name, RequestUsage(input_tokens=1_000))
    writing = _cost(name, RequestUsage(output_tokens=1_000))
    if reading is None or writing is None:
        return None
    return Price(input=reading * 1_000, output=writing * 1_000)


def _cost(name: str, usage: RequestUsage, price: Price | None = None) -> Decimal | None:
    if price:
        return price.of(usage.input_tokens, usage.output_tokens)
    service, model, address = price_name(name)
    return _listed(
        ModelResponse(
            parts=[],
            usage=usage,
            model_name=model,
            provider_name=service,
            provider_url=address,
        )
    )


def _listed(answer: ModelResponse) -> Decimal | None:
    try:
        return answer.cost().total_price
    except LookupError, ValueError:  # no list price, or an answer from the store
        return None


def _refusal(exc: ModelHTTPError) -> str:
    """Return what the service says, in one line."""
    body = exc.body
    error = body.get("error", body) if isinstance(body, dict) else None
    said = error.get("message") if isinstance(error, dict) else None
    return f"HTTP {exc.status_code}: {said or body}"


ANSWER_TOOL = "final_result"  # the name that Pydantic AI gives to an answer
ATTEMPTS = 3  # for a request that gets no answer


def _history(
    text: str, earlier: Sequence[tuple[BaseModel, str]], in_json: bool
) -> list[ModelMessage]:
    """Return the conversation up to the last of the *earlier* answers."""
    messages: list[ModelMessage] = []
    questions = [text, *(question for _, question in earlier)]
    for number, (answer, _) in enumerate(earlier):
        messages.append(ModelRequest(parts=[UserPromptPart(questions[number])]))
        if in_json:
            messages.append(ModelResponse(parts=[TextPart(answer.model_dump_json())]))
            continue
        id_ = f"answer_{number}"
        call = ToolCallPart(ANSWER_TOOL, answer.model_dump(), id_)
        messages += [
            ModelResponse(parts=[call]),
            ModelRequest(parts=[ToolReturnPart(ANSWER_TOOL, "Received.", id_)]),
        ]
    return messages


def _settings(model: Model | str) -> ModelSettings:
    if isinstance(model, BedrockConverseModel):
        return {}  # Its client has the limit, and a request cannot carry one.
    return {"timeout": LOCAL_TIMEOUT if isinstance(model, LocalModel) else TIMEOUT}


class StructuredModel:
    """Asks a model for an answer of a fixed form."""

    def __init__(
        self,
        model: Model | str,
        name: str,
        store: CallStore,
        *,
        on_cost: Callable[[Decimal], None] = lambda _: None,
        price: Price | None = None,
    ) -> None:
        """Connect the model.

        *on_cost* gets the price of each call in dollars. It comes from *price*, or
        from the list prices.
        """
        self.name = name
        self._on_cost = on_cost
        self._price = price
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
        in_json = answers_in_json(self._model)
        agent = Agent(
            self._model,
            output_type=NativeOutput(output_type, template=SCHEMA)
            if in_json
            else output_type,
            retries=1,
            # A missing key is then an error of the call below.
            defer_model_check=True,
        )
        history = _history(text, earlier, in_json)
        for attempt in range(1, ATTEMPTS + 1):
            messages: list[ModelMessage] = []
            try:
                with capture_run_messages() as messages:
                    result = await agent.run(
                        earlier[-1][1] if earlier else text,
                        instructions=instructions,
                        message_history=history,
                        model_settings=_settings(self._model),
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
            except (UserError, GoogleAuthError) as exc:
                raise ModelError(f"{self.name}: {exc}") from exc
            finally:
                # An answer that does not fit the schema is paid too.
                self._pay(messages[len(history) :])
        self._store.put(key, result.output.model_dump_json())
        return result.output

    def _pay(self, messages: Sequence[ModelMessage]) -> None:
        answers = [each for each in messages if isinstance(each, ModelResponse)]
        if cost := sum(map(self._cost_of, answers), Decimal(0)):
            self._on_cost(cost)

    def _cost_of(self, answer: ModelResponse) -> Decimal:
        if self._price:  # It can be zero.
            return self._price.of(answer.usage.input_tokens, answer.usage.output_tokens)
        # An answer from a cloud names the maker of the model, whose prices do not
        # count there. So the own name comes first.
        return _cost(self.name, answer.usage) or _listed(answer) or Decimal(0)
