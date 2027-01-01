"""The services with models. Each one has an adapter that builds its models.

Only this module knows how the services differ. A new service needs a function that
builds its models, and an entry in ``PROVIDERS``.
"""

import os
import re
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from typing import Any, Final

from anthropic import (
    AsyncAnthropicBedrockMantle,
    AsyncAnthropicFoundry,
    AsyncAnthropicVertex,
)
from openai import AsyncOpenAI
from pydantic_ai.exceptions import UserError
from pydantic_ai.models import Model, infer_model
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.anthropic import AnthropicProvider
from pydantic_ai.providers.azure import AzureProvider
from pydantic_ai.providers.bedrock_mantle import BedrockMantleProvider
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

type Build = Callable[[ModelSpec, str], Model]
"""Returns a model for the key of its service, which can be empty."""


class LocalModel(OpenAIChatModel):
    """A model on an own computer. It is slower, and no list price counts for it."""


@dataclass(frozen=True)
class Provider:
    """A service, and what a person has to enter for it."""

    label: str
    example: str
    """The name of one of its models."""

    build: Build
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

    prices: str = ""
    """The name of the service in the list prices, if it has another one there."""


# ── Adapters ─────────────────────────────────────────────────────────────


def _named(name: str, service: Callable[..., Any]) -> Build:
    """Let Pydantic AI choose the interface that fits the model."""
    return lambda spec, key: infer_model(
        f"{name}:{spec.model}", lambda _: service(api_key=key)
    )


def local_model(model: str, address: str, key: str = "") -> LocalModel:
    """Return a model on an own computer. Most of these servers ask for no key."""
    provider = OpenAICompatibleProvider("local", base_url=address, api_key=key or None)
    return LocalModel(model, provider=provider)


def _compatible(spec: ModelSpec, key: str) -> Model:
    provider = OpenAICompatibleProvider(
        spec.provider, base_url=spec.address, api_key=key or None
    )
    return OpenAIChatModel(spec.model, provider=provider)


def _claude(spec: ModelSpec, client: Any) -> Model:
    return AnthropicModel(
        spec.model, provider=AnthropicProvider(anthropic_client=client)
    )


def _azure_openai(spec: ModelSpec, key: str) -> Model:
    address = f"https://{spec.resource}.openai.azure.com/openai/v1/"
    return OpenAIChatModel(
        spec.model, provider=AzureProvider(azure_endpoint=address, api_key=key)
    )


def _azure_claude(spec: ModelSpec, key: str) -> Model:
    address = f"https://{spec.resource}.services.ai.azure.com/anthropic/"
    return _claude(spec, AsyncAnthropicFoundry(base_url=address, api_key=key))


def _aws_openai(spec: ModelSpec, key: str) -> Model:
    return infer_model(
        f"bedrock-mantle:{spec.model}",
        lambda _: BedrockMantleProvider(region_name=spec.region, api_key=key),
    )


def _aws_claude(spec: ModelSpec, key: str) -> Model:
    address = f"https://bedrock-mantle.{spec.region}.api.aws/anthropic"
    client = AsyncAnthropicBedrockMantle(
        aws_region=spec.region, base_url=address, api_key=key
    )
    return _claude(spec, client)


def _google_address(region: str) -> str:
    host = "" if region == "global" else f"{region}-"
    return f"https://{host}aiplatform.googleapis.com/v1"


def _google_openai(spec: ModelSpec, key: str) -> Model:
    client = AsyncOpenAI(
        base_url=f"{_google_address(spec.region)}/projects/{spec.project}"
        f"/locations/{spec.region}/endpoints/openapi",
        # It is called before each request, because the sign-in ends after an hour.
        api_key=GoogleLogin(key),
    )
    provider = OpenAICompatibleProvider(spec.provider, openai_client=client)
    return OpenAIChatModel(spec.model, provider=provider)


def _google_claude(spec: ModelSpec, key: str) -> Model:
    client = AsyncAnthropicVertex(
        region=spec.region,
        project_id=spec.project,
        base_url=_google_address(spec.region),
        credentials=account_of(key) if key else None,
    )
    return _claude(spec, client)


PROVIDERS: Final[Mapping[str, Provider]] = {
    "anthropic": Provider(
        "Anthropic",
        "claude-haiku-5-5",
        _named("anthropic", AnthropicProvider),
        variable="ANTHROPIC_API_KEY",
    ),
    "openai": Provider(
        "OpenAI",
        "gpt-5-mini",
        _named("openai", OpenAIProvider),
        variable="OPENAI_API_KEY",
    ),
    "openrouter": Provider(
        "OpenRouter",
        "openai/gpt-5-mini",
        _named("openrouter", OpenRouterProvider),
        variable="OPENROUTER_API_KEY",
    ),
    "azure-openai": Provider(
        "OpenAI on Azure",
        "gpt-5-mini",
        _azure_openai,
        place=("resource",),
        variable="AZURE_OPENAI_API_KEY",
        cloud="Azure",
        prices="azure",
    ),
    "azure-anthropic": Provider(
        "Anthropic on Azure",
        "claude-haiku-5-5",
        _azure_claude,
        place=("resource",),
        variable="ANTHROPIC_FOUNDRY_API_KEY",
        cloud="Azure",
        prices="azure",
    ),
    "aws-openai": Provider(
        "OpenAI on AWS",
        "openai.gpt-oss-120b",
        _aws_openai,
        place=("region",),
        variable="AWS_BEARER_TOKEN_BEDROCK",
        cloud="AWS",
        prices="aws",
    ),
    "aws-anthropic": Provider(
        "Anthropic on AWS",
        "anthropic.claude-haiku-5-5",
        _aws_claude,
        place=("region",),
        variable="AWS_BEARER_TOKEN_BEDROCK",
        cloud="AWS",
        prices="aws",
    ),
    "google-openai": Provider(
        "OpenAI on Google Cloud",
        "openai/gpt-oss-120b-maas",
        _google_openai,
        place=("project", "region"),
        variable="GOOGLE_APPLICATION_CREDENTIALS",
        takes_account=True,
        cloud="Google Cloud",
        prices="google",
    ),
    "google-anthropic": Provider(
        "Anthropic on Google Cloud",
        "claude-haiku-5-5",
        _google_claude,
        place=("project", "region"),
        variable="GOOGLE_APPLICATION_CREDENTIALS",
        takes_account=True,
        cloud="Google Cloud",
        prices="google",
    ),
    "ollama": Provider(
        "Ollama",
        "gemma3:12b",
        _compatible,
        place=("address",),
        address="http://localhost:11434/v1",
    ),
    "compatible": Provider(
        "OpenAI-compatible", "gemma-3-12b-it", _compatible, place=("address",)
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
    if is_local(spec, allowed_hosts):
        return local_model(spec.model, spec.address, key)
    try:
        return provider.build(spec, key)
    except UserError as exc:
        raise ModelError(f"{spec.key}: {exc}") from exc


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
