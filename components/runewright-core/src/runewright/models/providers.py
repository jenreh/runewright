"""The services with models, each as a provider of Pydantic AI.

Only this module knows how the services differ. A new service needs a function that
connects it, and an entry in ``PROVIDERS``.
"""

import os
import re
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from functools import partial
from typing import Any, Final

from anthropic import (
    AsyncAnthropicBedrockMantle,
    AsyncAnthropicFoundry,
    AsyncAnthropicVertex,
)
from botocore.exceptions import BotoCoreError
from openai import AsyncOpenAI
from pydantic_ai.exceptions import UserError
from pydantic_ai.models import Model, infer_model
from pydantic_ai.models.bedrock import BedrockConverseModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers import Provider as Service
from pydantic_ai.providers.anthropic import AnthropicProvider
from pydantic_ai.providers.azure import AzureProvider
from pydantic_ai.providers.bedrock import BedrockProvider
from pydantic_ai.providers.ollama import OllamaProvider
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.providers.openai_compatible import OpenAICompatibleProvider
from pydantic_ai.providers.openrouter import OpenRouterProvider

from runewright.models.domain import (
    ModelError,
    ModelSpec,
    is_own_address,
    runs_in_ollama_cloud,
)
from runewright.models.google import GoogleLogin, account_of

TIMEOUT = 120  # seconds, an answer of a small model takes less than one minute

type Connect = Callable[[ModelSpec, str], Service[Any]]
"""Connects a service with its key, which can be empty."""


class LocalModel(OpenAIChatModel):
    """A model on an own computer. It is slower, and no list price counts for it."""


def _fitting_model(name: str, *, provider: Service[Any]) -> Model:
    """Let Pydantic AI choose the interface that fits the model."""
    return infer_model(f"{provider.name}:{name}", lambda _: provider)


@dataclass(frozen=True)
class Provider:
    """A service, and what a person has to enter for it."""

    label: str
    example: str
    """The name of one of its models."""

    connect: Connect
    model: Callable[..., Model] = _fitting_model
    """Returns a model of the service."""

    place: tuple[str, ...] = ()
    """The fields of ``ModelSpec`` that say where the service is."""

    address: str = ""
    """The usual address, or nothing."""

    variable: str = ""
    """Without a key of its own, a model uses this variable of the environment."""

    takes_account: bool = False
    """Whether the key is the file of a service account of Google."""

    cloud: str = ""
    """The company that runs the model, if it is not the one that made it."""

    maker: str = ""
    """The service of the company that made the models, if a cloud only has those."""

    prices: str = ""
    """The name of the service in the list prices, if it has another one there."""


# ── Services ─────────────────────────────────────────────────────────────


def _azure_openai(spec: ModelSpec, key: str) -> Service[Any]:
    address = f"https://{spec.resource}.openai.azure.com/openai/v1/"
    return AzureProvider(azure_endpoint=address, api_key=key)


def _azure_claude(spec: ModelSpec, key: str) -> Service[Any]:
    address = f"https://{spec.resource}.services.ai.azure.com/anthropic/"
    client = AsyncAnthropicFoundry(base_url=address, api_key=key)
    return AnthropicProvider(anthropic_client=client)


def _aws_claude(spec: ModelSpec, key: str) -> Service[Any]:
    # The text stays in the region here. In most regions, the interface of the other
    # models needs a name like "eu.anthropic.claude…", which can send it elsewhere.
    address = f"https://bedrock-mantle.{spec.region}.api.aws/anthropic"
    client = AsyncAnthropicBedrockMantle(
        aws_region=spec.region, base_url=address, api_key=key
    )
    return AnthropicProvider(anthropic_client=client)


def _aws_bedrock(spec: ModelSpec, key: str) -> Service[Any]:
    return BedrockProvider(
        api_key=key,
        region_name=spec.region,
        base_url=f"https://bedrock-runtime.{spec.region}.amazonaws.com",
        aws_read_timeout=TIMEOUT,
    )


def _google_address(region: str) -> str:
    host = "" if region == "global" else f"{region}-"
    return f"https://{host}aiplatform.googleapis.com/v1"


def _google_openai(spec: ModelSpec, key: str) -> Service[Any]:
    client = AsyncOpenAI(
        base_url=f"{_google_address(spec.region)}/projects/{spec.project}"
        f"/locations/{spec.region}/endpoints/openapi",
        # It is called before each request, because the sign-in ends after an hour.
        api_key=GoogleLogin(key),
    )
    return OpenAICompatibleProvider(spec.provider, openai_client=client)


def _google_claude(spec: ModelSpec, key: str) -> Service[Any]:
    client = AsyncAnthropicVertex(
        region=spec.region,
        project_id=spec.project,
        base_url=_google_address(spec.region),
        credentials=account_of(key) if key else None,
    )
    return AnthropicProvider(anthropic_client=client)


def _ollama(spec: ModelSpec, key: str) -> Service[Any]:
    # Without a key, the library would send the one of the environment.
    return OllamaProvider(base_url=spec.address, api_key=key or "none")


def _compatible(spec: ModelSpec, key: str) -> Service[Any]:
    return OpenAICompatibleProvider(
        spec.provider, base_url=spec.address, api_key=key or None
    )


_on_azure = partial(Provider, place=("resource",), cloud="Azure", prices="azure")
_on_aws = partial(
    Provider,
    place=("region",),
    variable="AWS_BEARER_TOKEN_BEDROCK",
    cloud="AWS",
    prices="aws",
)
_on_google = partial(
    Provider,
    place=("project", "region"),
    variable="GOOGLE_APPLICATION_CREDENTIALS",
    takes_account=True,
    cloud="Google Cloud",
    prices="google",
)

PROVIDERS: Final[Mapping[str, Provider]] = {
    "anthropic": Provider(
        "Anthropic",
        "claude-haiku-5-5",
        lambda _, key: AnthropicProvider(api_key=key),
        variable="ANTHROPIC_API_KEY",
    ),
    "openai": Provider(
        "OpenAI",
        "gpt-5-mini",
        lambda _, key: OpenAIProvider(api_key=key),
        variable="OPENAI_API_KEY",
    ),
    "openrouter": Provider(
        "OpenRouter",
        "openai/gpt-5-mini",
        lambda _, key: OpenRouterProvider(api_key=key),
        variable="OPENROUTER_API_KEY",
    ),
    "azure-openai": _on_azure(
        "OpenAI on Azure",
        "gpt-5-mini",
        _azure_openai,
        OpenAIChatModel,
        variable="AZURE_OPENAI_API_KEY",
        maker="openai",
    ),
    "azure-anthropic": _on_azure(
        "Anthropic on Azure",
        "claude-haiku-5-5",
        _azure_claude,
        variable="ANTHROPIC_FOUNDRY_API_KEY",
        maker="anthropic",
    ),
    "aws-anthropic": _on_aws(
        "Anthropic on AWS",
        "anthropic.claude-haiku-5-5",
        _aws_claude,
        maker="anthropic",
    ),
    "aws-bedrock": _on_aws("AWS", "nvidia.nemotron-nano-3-30b", _aws_bedrock),
    "google-openai": _on_google(
        "OpenAI on Google Cloud",
        "openai/gpt-oss-120b-maas",
        _google_openai,
        OpenAIChatModel,
        maker="openai",
    ),
    "google-anthropic": _on_google(
        "Anthropic on Google Cloud",
        "claude-haiku-5-5",
        _google_claude,
        maker="anthropic",
    ),
    "ollama": Provider(
        "Ollama",
        "gemma3:12b",
        _ollama,
        place=("address",),
        address="http://localhost:11434/v1",
    ),
    "compatible": Provider(
        "OpenAI-compatible",
        "gemma-3-12b-it",
        _compatible,
        OpenAIChatModel,
        place=("address",),
    ),
}


# ── Use ──────────────────────────────────────────────────────────────────


def _provider(spec: ModelSpec) -> Provider:
    if provider := PROVIDERS.get(spec.provider):
        return provider
    raise ModelError(f"{spec.provider} is not a known service")


def is_local(spec: ModelSpec, allowed_hosts: Collection[str] = ()) -> bool:
    """Return whether the text of a document stays on the own computers."""
    return (
        "address" in _provider(spec).place
        and is_own_address(spec.address, allowed_hosts)
        and not runs_in_ollama_cloud(spec.model)
    )


def connect(spec: ModelSpec, allowed_hosts: Collection[str] = ()) -> Model:
    """Return the model. Raise ``ModelError`` if its key or its service is missing."""
    provider = _provider(spec)
    key = _key(spec, provider)
    model = LocalModel if is_local(spec, allowed_hosts) else provider.model
    try:
        return model(spec.model, provider=provider.connect(spec, key))
    except (UserError, BotoCoreError) as exc:
        raise ModelError(f"{spec.key}: {exc}") from exc


def answers_in_json(model: Model | str) -> bool:
    """Return whether the model answers with JSON, and not with the call of a tool.

    A local server checks its answer against a schema, but not a tool call. Some models
    on Bedrock, e.g., Nemotron, cannot be made to call a tool.
    """
    if isinstance(model, BedrockConverseModel):
        can_force_a_tool = model.profile.get("bedrock_supports_tool_choice", False)
        knows_schemas = model.profile.get("supports_json_schema_output", False)
        return knows_schemas and not can_force_a_tool
    return isinstance(model, LocalModel)


def _key(spec: ModelSpec, provider: Provider) -> str:
    if spec.api_key:
        return spec.api_key.get_secret_value()
    # The library of Google looks for its sign-in itself, also outside of the variable.
    if not provider.variable or provider.takes_account:
        return ""
    if key := os.environ.get(provider.variable):
        return key
    raise ModelError(
        f"{spec.key}: there is no key for this model. Enter one, or set the variable"
        f" {provider.variable} on the server."
    )


def price_name(key: str) -> tuple[str, str, str | None]:
    """Return the service, the model and the address under which a price is listed."""
    service, _, model = key.partition(":")
    provider = PROVIDERS.get(service)
    if provider is None or not provider.place:
        return service, model or key, None
    # The place comes last. The name of a model can have the same sign.
    model, _, place = model.rpartition("@")
    address = place if re.match("https?://", place) else None
    return provider.prices or service, model, address
