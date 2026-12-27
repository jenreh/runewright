"""Calls through Pydantic AI.

A call that reads a document has no tools, and its answer must fit the schema.
"""

import hashlib
import json
from collections.abc import Collection

from pydantic import BaseModel, ValidationError
from pydantic_ai import Agent
from pydantic_ai.exceptions import (
    ModelAPIError,
    ModelHTTPError,
    UnexpectedModelBehavior,
    UserError,
)
from pydantic_ai.models import Model
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai_compatible import OpenAICompatibleProvider

from runewright.models.domain import (
    DEFAULT_MODEL,
    ModelError,
    Profile,
    check_local_address,
)
from runewright.models.repositories import CallStore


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


def _refusal(exc: ModelHTTPError) -> str:
    """Return what the service says, in one line."""
    body = exc.body
    error = body.get("error", body) if isinstance(body, dict) else None
    said = error.get("message") if isinstance(error, dict) else None
    return f"HTTP {exc.status_code}: {said or body}"


class StructuredModel:
    """Asks a model for an answer of a fixed form."""

    def __init__(self, model: Model | str, name: str, store: CallStore) -> None:
        self.name = name
        self._model = model
        self._store = store

    async def ask[T: BaseModel](
        self, instructions: str, text: str, output_type: type[T], run: int
    ) -> T | None:
        """Return the answer, or ``None`` if it is invalid twice."""
        parts = [self.name, instructions, text, output_type.model_json_schema(), run]
        key = hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()
        if (stored := self._store.get(key)) is not None:
            try:
                return output_type.model_validate_json(stored)
            except ValidationError:
                pass  # a damaged file is asked again
        try:
            agent = Agent(self._model, output_type=output_type, retries=1)
            result = await agent.run(text, instructions=instructions)
        except UnexpectedModelBehavior:
            return None
        except ModelHTTPError as exc:
            # Without the request id, the same refusal is shown only once.
            raise ModelError(f"{self.name}: {_refusal(exc)}") from exc
        except (ModelAPIError, UserError) as exc:
            raise ModelError(f"{self.name}: {exc}") from exc
        self._store.put(key, result.output.model_dump_json())
        return result.output
