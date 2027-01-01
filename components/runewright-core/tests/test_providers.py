"""The services with models, and what each of them costs."""

import asyncio
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from anthropic import AsyncAnthropicVertex
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from pydantic import BaseModel, SecretStr, ValidationError
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models import Model, override_allow_model_requests
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.models.bedrock import BedrockConverseModel
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.models.openai import OpenAIChatModel, OpenAIResponsesModel
from pydantic_ai.models.openrouter import OpenRouterModel
from pydantic_ai.usage import RequestUsage
from runewright.models import (
    PROVIDERS,
    CallStore,
    ModelError,
    ModelSpec,
    Price,
    StructuredModel,
    connect,
    is_local,
    list_price,
    price_of,
)
from runewright.models.providers import LocalModel

OLLAMA = "http://localhost:11434/v1"


def _spec(provider: str, model: str, address: str = "", **values: Any) -> ModelSpec:
    fields: dict[str, Any] = {"api_key": SecretStr("not-a-key")} | values
    return ModelSpec(provider=provider, model=model, address=address, **fields)


AZURE_OPENAI = _spec("azure-openai", "gpt-5-mini", resource="contoso")
AZURE_CLAUDE = _spec("azure-anthropic", "claude-haiku-5-5", resource="contoso")
AWS_OPENAI = _spec("aws-bedrock", "openai.gpt-oss-120b-1:0", region="eu-central-1")
AWS_CLAUDE = _spec("aws-anthropic", "anthropic.claude-haiku-5-5", region="eu-central-1")
AWS_NEMOTRON = _spec("aws-bedrock", "nvidia.nemotron-nano-3-30b", region="eu-central-1")
GOOGLE: dict[str, Any] = {
    "project": "runes-1",
    "region": "europe-west1",
    "api_key": None,
}
GOOGLE_OPENAI = _spec("google-openai", "openai/gpt-oss-120b-maas", **GOOGLE)
GOOGLE_CLAUDE = _spec("google-anthropic", "claude-haiku-5-5", **GOOGLE)
CLOUDS = [
    AZURE_OPENAI,
    AZURE_CLAUDE,
    AWS_OPENAI,
    AWS_CLAUDE,
    GOOGLE_OPENAI,
    GOOGLE_CLAUDE,
    AWS_NEMOTRON,
]


def _key_of(model: Model) -> object:
    """The key with which the client of a model signs its requests."""
    if isinstance(model, BedrockConverseModel):
        return model.client._request_signer._auth_token.token
    assert isinstance(model, AnthropicModel | OpenAIChatModel | OpenAIResponsesModel)
    client = model.client
    assert not isinstance(client, AsyncAnthropicVertex)  # signs in without a key
    return client.api_key


def _name(value: object) -> str:
    return value.key if isinstance(value, ModelSpec) else ""


def test_the_key_of_a_model_names_its_service_and_its_address() -> None:
    hosted = _spec("anthropic", "claude-haiku-5-5")
    own = _spec("ollama", "gemma3:12b", OLLAMA)

    # Earlier runs and stored answers have this name.
    assert hosted.key == "anthropic:claude-haiku-5-5"
    assert own.key == f"ollama:gemma3:12b@{OLLAMA}"
    # The same model somewhere else is another one: other people receive the text.
    assert AZURE_OPENAI.key == "azure-openai:gpt-5-mini@contoso"
    assert GOOGLE_CLAUDE.key == (
        "google-anthropic:claude-haiku-5-5@runes-1/europe-west1"
    )


def test_the_key_of_a_service_is_not_shown() -> None:
    spec = _spec("anthropic", "claude-haiku-5-5", api_key=SecretStr("very-secret"))

    assert "very-secret" not in repr(spec)
    assert "very-secret" not in spec.model_dump_json()


@pytest.mark.parametrize(
    ("spec", "kind"),
    [
        (_spec("anthropic", "claude-haiku-5-5"), AnthropicModel),
        (_spec("openai", "gpt-5.2"), OpenAIResponsesModel),
        (_spec("openrouter", "anthropic/claude-haiku-5.5"), OpenRouterModel),
        (_spec("ollama", "gemma3:12b", OLLAMA), LocalModel),
        (_spec("compatible", "gemma", "https://ai.example.com/v1"), OpenAIChatModel),
    ],
    ids=_name,
)
def test_every_service_has_an_adapter(spec, kind) -> None:
    model = connect(spec)

    assert isinstance(model, kind)
    assert model.model_name == spec.model


@pytest.mark.parametrize(
    ("spec", "kind", "address"),
    [
        (AZURE_OPENAI, OpenAIChatModel, "https://contoso.openai.azure.com/openai/v1/"),
        (
            AZURE_CLAUDE,
            AnthropicModel,
            "https://contoso.services.ai.azure.com/anthropic/",
        ),
        (
            AWS_OPENAI,
            BedrockConverseModel,
            "https://bedrock-runtime.eu-central-1.amazonaws.com",
        ),
        (
            AWS_CLAUDE,
            AnthropicModel,
            "https://bedrock-mantle.eu-central-1.api.aws/anthropic/",
        ),
        (
            GOOGLE_OPENAI,
            OpenAIChatModel,
            "https://europe-west1-aiplatform.googleapis.com/v1/projects/runes-1"
            "/locations/europe-west1/endpoints/openapi/",
        ),
        (
            GOOGLE_CLAUDE,
            AnthropicModel,
            "https://europe-west1-aiplatform.googleapis.com/v1/",
        ),
        (
            AWS_NEMOTRON,
            BedrockConverseModel,
            "https://bedrock-runtime.eu-central-1.amazonaws.com",
        ),
    ],
    ids=_name,
)
def test_a_cloud_gets_the_text_in_the_chosen_place(
    monkeypatch, spec, kind, address
) -> None:
    # These would move the text to another place without a word.
    monkeypatch.setenv("ANTHROPIC_FOUNDRY_BASE_URL", "https://elsewhere.test/")
    monkeypatch.setenv("ANTHROPIC_BEDROCK_MANTLE_BASE_URL", "https://elsewhere.test/")
    monkeypatch.setenv("ANTHROPIC_VERTEX_BASE_URL", "https://elsewhere.test/")
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://elsewhere.test/")
    monkeypatch.setenv("AWS_ENDPOINT_URL", "https://elsewhere.test/")
    monkeypatch.setenv("AWS_ENDPOINT_URL_BEDROCK_RUNTIME", "https://elsewhere.test/")

    model = connect(spec)

    assert isinstance(model, kind)
    assert (model.model_name, str(model.base_url)) == (spec.model, address)
    assert not is_local(spec)


def test_a_model_on_bedrock_has_as_long_as_every_hosted_one() -> None:
    """Its service takes no limit with a request, so the client has it."""
    model = connect(AWS_NEMOTRON)

    assert isinstance(model, BedrockConverseModel)
    assert model.client.meta.config.read_timeout == 120


def test_a_wrong_profile_of_aws_is_an_error_of_the_model(monkeypatch) -> None:
    monkeypatch.setenv("AWS_PROFILE", "no-such-profile")

    with pytest.raises(ModelError, match="no-such-profile"):
        connect(AWS_NEMOTRON)


def test_the_global_place_of_google_has_an_address_of_its_own() -> None:
    model = connect(GOOGLE_OPENAI.model_copy(update={"region": "global"}))

    assert str(model.base_url).startswith("https://aiplatform.googleapis.com/")


@pytest.mark.parametrize("field", ["resource", "region", "project"])
@pytest.mark.parametrize("wrong", ["evil.test/#", "a.b", "a@b", "a b", "a\n"])
def test_a_place_cannot_change_the_address(field, wrong) -> None:
    with pytest.raises(ValidationError):
        _spec("aws-bedrock", AWS_NEMOTRON.model, **{field: wrong})


def test_every_service_says_what_a_person_has_to_enter() -> None:
    assert {name: each.place for name, each in PROVIDERS.items()} == {
        "anthropic": (),
        "openai": (),
        "openrouter": (),
        "azure-openai": ("resource",),
        "azure-anthropic": ("resource",),
        "aws-anthropic": ("region",),
        "aws-bedrock": ("region",),
        "google-openai": ("project", "region"),
        "google-anthropic": ("project", "region"),
        "ollama": ("address",),
        "compatible": ("address",),
    }
    assert all(each.label and each.example for each in PROVIDERS.values())


@pytest.mark.parametrize(
    ("spec", "variable"),
    [
        (_spec("anthropic", "claude-haiku-5-5"), "ANTHROPIC_API_KEY"),
        (_spec("openai", "gpt-5.2"), "OPENAI_API_KEY"),
        (_spec("openrouter", "openai/gpt-5.2"), "OPENROUTER_API_KEY"),
        (AZURE_OPENAI, "AZURE_OPENAI_API_KEY"),
        (AZURE_CLAUDE, "ANTHROPIC_FOUNDRY_API_KEY"),
        (AWS_OPENAI, "AWS_BEARER_TOKEN_BEDROCK"),
        (AWS_CLAUDE, "AWS_BEARER_TOKEN_BEDROCK"),
        (AWS_NEMOTRON, "AWS_BEARER_TOKEN_BEDROCK"),
    ],
    ids=_name,
)
def test_without_a_key_the_one_of_the_environment_counts(
    monkeypatch, spec, variable
) -> None:
    spec = spec.model_copy(update={"api_key": None})
    monkeypatch.setenv(variable, "from-the-environment")
    assert _key_of(connect(spec)) == "from-the-environment"

    monkeypatch.delenv(variable)
    with pytest.raises(ModelError, match=variable):
        connect(spec)


def test_the_key_for_openai_goes_to_no_other_service(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "for-openai-only")
    model = connect(
        _spec("compatible", "gemma", "https://ai.example.com/v1", api_key=None)
    )

    assert _key_of(model) != "for-openai-only"


@pytest.mark.parametrize(
    ("spec", "problem"),
    [
        (_spec("clippy", "paper"), "clippy is not a known service"),
        (_spec("openrouter", "gpt-5-mini"), "must be prefixed"),
        # The library knows that the interface of AWS does not have this one.
        (_spec("aws-bedrock", "openai.gpt-5.4", region="eu-west-1"), "not served"),
    ],
)
def test_a_wrong_name_is_an_error_of_the_model(spec, problem) -> None:
    with pytest.raises(ModelError, match=problem):
        connect(spec)


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        (_spec("ollama", "gemma3:12b", OLLAMA), True),
        (_spec("compatible", "gemma", "http://127.0.0.1:8080/v1"), True),
        (_spec("compatible", "gemma", "http://models.internal/v1"), True),
        (_spec("compatible", "gemma", "https://ai.example.com/v1"), False),
        (_spec("compatible", "gemma", "https://localhost.example.com/v1"), False),
        # The address of a service that takes none has no effect.
        (_spec("anthropic", "claude-haiku-5-5", OLLAMA), False),
        # The server on this computer passes these on to ollama.com.
        (_spec("ollama", "gpt-oss:120b-cloud", OLLAMA), False),
        (_spec("ollama", "gemma4:cloud", OLLAMA), False),
        (_spec("compatible", "gemma4:cloud", OLLAMA), False),
    ],
    ids=_name,
)
def test_only_a_model_on_an_own_computer_is_local(spec, expected) -> None:
    assert is_local(spec, ["models.internal"]) is expected
    assert isinstance(connect(spec, ["models.internal"]), LocalModel) is expected


@pytest.mark.parametrize("name", ["gemma3:12b", "gemma4:cloud"])
def test_ollama_is_asked_as_ollama(monkeypatch, name) -> None:
    """It reads some fields of a request in another way than OpenAI."""
    monkeypatch.setenv("OLLAMA_API_KEY", "for-ollama-com-only")
    model = connect(_spec("ollama", name, OLLAMA, api_key=None))

    assert model.system == "ollama"
    assert _key_of(model) != "for-ollama-com-only"


# ── The sign-in of Google ──────────────────────────────────────────────────


@pytest.fixture(scope="module")
def account() -> str:
    """The key of a service account that exists nowhere."""
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = private.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    return json.dumps(
        {
            "type": "service_account",
            "client_email": "runes@runes-1.iam.gserviceaccount.com",
            "token_uri": "https://oauth2.googleapis.com/token",
            "private_key": pem.decode(),
        }
    )


@pytest.mark.parametrize("spec", [GOOGLE_OPENAI, GOOGLE_CLAUDE], ids=_name)
def test_google_takes_the_key_of_a_service_account(spec, account) -> None:
    assert connect(spec.model_copy(update={"api_key": SecretStr(account)}))


@pytest.mark.parametrize("spec", [GOOGLE_OPENAI, GOOGLE_CLAUDE], ids=_name)
@pytest.mark.parametrize("wrong", ["sk-secret", '{"type": "sk-secret"}', "[1]"])
def test_another_key_is_refused_without_showing_it(spec, wrong) -> None:
    with pytest.raises(ModelError, match="service account") as caught:
        connect(spec.model_copy(update={"api_key": SecretStr(wrong)}))

    assert "sk-secret" not in str(caught.value)


class Answer(BaseModel):
    word: str


@pytest.mark.parametrize("spec", [GOOGLE_OPENAI, GOOGLE_CLAUDE], ids=_name)
def test_a_failed_sign_in_is_an_error_of_the_model(
    monkeypatch, tmp_path: Path, spec
) -> None:
    """The run then stops with a sentence, and not as a fault of the program."""
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(tmp_path / "no.json"))
    model = StructuredModel(connect(spec), spec.key, CallStore(tmp_path))

    with (
        override_allow_model_requests(True),
        pytest.raises(ModelError, match=r"no\.json"),
    ):
        asyncio.run(model.ask("Read.", "P-1", Answer, 0))


# ── Prices ─────────────────────────────────────────────────────────────────


def test_the_list_price_is_known_for_the_large_services() -> None:
    price = list_price("openai:gpt-5.2")

    assert price is not None
    assert price.of(1_000_000, 0) == price.input
    assert price.output > price.input > 0


@pytest.mark.parametrize(
    "spec", [AZURE_OPENAI, AZURE_CLAUDE, AWS_CLAUDE, *CLOUDS[4:]], ids=_name
)
def test_the_clouds_have_list_prices(spec) -> None:
    assert list_price(spec.key) is not None


def test_a_dated_name_keeps_its_price() -> None:
    """Google puts the date after the same sign that comes before the place."""
    dated = _spec("google-anthropic", "claude-haiku-4-5@20251001", **GOOGLE)

    assert list_price(dated.key) == list_price("anthropic:claude-haiku-4-5")


def test_a_call_in_a_cloud_is_never_free_by_mistake(tmp_path) -> None:
    """The answer only says "anthropic", and Anthropic has no model of this name."""
    costs: list[Decimal] = []

    def answer(messages, info):
        return ModelResponse(
            parts=[ToolCallPart(info.output_tools[0].name, {"word": "pump"})],
            usage=RequestUsage(input_tokens=1_000, output_tokens=200),
            model_name=AWS_CLAUDE.model,
            provider_name="anthropic",
        )

    model = StructuredModel(
        FunctionModel(answer),
        AWS_CLAUDE.key,
        CallStore(tmp_path),
        on_cost=costs.append,
    )
    asyncio.run(model.ask("Read.", "P-1", Answer, 0))

    assert costs == [price_of(AWS_CLAUDE.key, 1_000, 200)]
    assert costs[0] > 0


def test_a_known_address_has_a_list_price_too() -> None:
    known = "compatible:llama-3.3-70b-versatile@https://api.groq.com/openai/v1"

    assert list_price(known) is not None


@pytest.mark.parametrize(
    "name",
    [
        "openai:no-such-model",
        # The name of a deployment on Azure says nothing about its model.
        "azure-openai:our-deployment@contoso",
        "compatible:gemma@https://ai.example.com/v1",
        # The name of a hosted model does not make an own model cost something.
        "compatible:claude-haiku-5-5@http://localhost:8080/v1",
    ],
)
def test_other_models_have_no_list_price(name) -> None:
    assert list_price(name) is None
    assert price_of(name, 1_000, 200) == 0


def test_a_price_of_your_own_counts_before_the_list_price() -> None:
    price = Price(input=Decimal(3), output=Decimal(15))

    assert price.of(1_000_000, 100_000) == Decimal("4.5")
    assert price_of("openai:gpt-5.2", 1_000_000, 100_000, price) == Decimal("4.5")


@pytest.mark.parametrize("wrong", ["-1", "NaN", "Infinity"])
def test_a_price_is_an_amount(wrong) -> None:
    with pytest.raises(ValidationError):
        Price.model_validate({"input": wrong, "output": 1})
