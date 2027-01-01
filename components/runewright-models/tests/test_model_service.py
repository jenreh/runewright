"""The models that an administrator sets, and who can use which of them."""

from decimal import Decimal

import pytest
from cryptography.fernet import Fernet
from pydantic import SecretStr
from runewright.models import ModelError, Price
from runewright_models import ModelEntry, ModelRefusedError, Problem
from sqlalchemy import text as sql

OLLAMA = "http://localhost:11434/v1"
SECRET = "sk-very-secret"  # noqa: S105

HAIKU = ModelEntry(provider="anthropic", model="claude-haiku-5-5", api_key=SECRET)
GEMMA = ModelEntry(provider="ollama", model="gemma3:12b", address=OLLAMA)
GATEWAY = ModelEntry(
    provider="compatible",
    model="gemma",
    address="https://ai.example.com/v1",
    price=Price(input=Decimal(1), output=Decimal(2)),
)

AZURE = ModelEntry(provider="azure-openai", model="gpt-5-mini", resource="contoso")
AWS = ModelEntry(
    provider="aws-anthropic",
    model="anthropic.claude-haiku-5-5",
    region="eu-central-1",
)
GOOGLE = ModelEntry(
    provider="google-anthropic",
    model="claude-haiku-5-5",
    project="runes-1",
    region="europe-west1",
)


def _with(entry: ModelEntry, **values: object) -> ModelEntry:
    return ModelEntry.model_validate(entry.model_dump() | values)


async def _problems(saving) -> dict[str, Problem]:
    with pytest.raises(ModelRefusedError) as caught:
        await saving
    return caught.value.problems


async def test_nobody_has_set_a_model_after_the_installation(models) -> None:
    assert await models.all() == []
    assert await models.offered("cloud") == []


async def test_a_new_model_is_on_and_shows_what_it_costs(models) -> None:
    await models.save(HAIKU)

    [haiku] = await models.all()

    assert haiku.key == "anthropic:claude-haiku-5-5"
    assert haiku.title == "Haiku 5.5"
    assert haiku.is_active
    assert haiku.receiver == "Anthropic"
    assert haiku.spec.price is None
    assert haiku.list_price.output > haiku.list_price.input > 0


async def test_an_own_title_and_an_own_price_count_first(models) -> None:
    price = Price(input=Decimal("0.1"), output=Decimal("0.4"))
    await models.save(_with(HAIKU, title=" For drafts ", price=price))

    [haiku] = await models.all()

    assert (haiku.title, haiku.spec.price) == ("For drafts", price)
    assert (await models.find(haiku.key, "cloud")).price == price


# ── Who receives the text ─────────────────────────────────────────────────


async def test_a_local_project_only_gets_models_on_own_computers(models) -> None:
    for entry in (
        HAIKU,
        GEMMA,
        GATEWAY,
        _with(GEMMA, address="http://models.internal/v1"),
        _with(GEMMA, model="gpt-oss:120b-cloud", price=GATEWAY.price),
        AZURE,
        AWS,
        GOOGLE,
    ):
        await models.save(entry)

    local = await models.offered("local")
    receivers = {each.key: each.receiver for each in await models.offered("cloud")}

    assert {each.key for each in local} == {
        f"ollama:gemma3:12b@{OLLAMA}",
        "ollama:gemma3:12b@http://models.internal/v1",
    }
    assert not any(each.receiver for each in local)
    assert len(receivers) == 8
    assert receivers[GATEWAY.spec.key] == "ai.example.com"
    assert receivers[f"ollama:gpt-oss:120b-cloud@{OLLAMA}"] == "Ollama"
    assert receivers[AZURE.spec.key] == "Azure (contoso)"
    assert receivers[AWS.spec.key] == "AWS (eu-central-1)"
    assert receivers[GOOGLE.spec.key] == "Google Cloud (europe-west1)"


async def test_a_worker_gets_no_hosted_model_for_a_local_project(models) -> None:
    await models.save(HAIKU)
    await models.save(GEMMA)

    assert (await models.find(GEMMA.spec.key, "local")).address == OLLAMA
    with pytest.raises(ModelError, match="claude-haiku-5-5"):
        await models.find(HAIKU.spec.key, "local")


async def test_a_model_that_is_off_or_gone_is_not_used(models) -> None:
    model_id = await models.save(HAIKU)

    await models.switch(model_id, is_active=False)
    assert await models.offered("cloud") == []
    assert not (await models.all())[0].is_active
    with pytest.raises(ModelError, match="no longer"):
        await models.find(HAIKU.spec.key, "cloud")

    await models.switch(model_id, is_active=True)
    assert await models.find(HAIKU.spec.key, "cloud")

    await models.delete(model_id)
    assert await models.all() == []
    with pytest.raises(ModelError, match="no longer"):
        await models.find(HAIKU.spec.key, "cloud")


async def test_a_run_shows_the_title_of_its_model(models) -> None:
    await models.save(_with(HAIKU, title="For drafts"))

    assert await models.titles() == {HAIKU.spec.key: "For drafts"}


# ── Keys ──────────────────────────────────────────────────────────────────


async def test_the_key_is_stored_encrypted_and_never_shown(models, database) -> None:
    await models.save(HAIKU)

    async with database() as session:
        stored = await session.scalar(sql("SELECT api_key FROM language_models"))
    [shown] = await models.all()

    assert stored
    assert SECRET not in stored
    assert shown.has_key
    assert SECRET not in f"{shown!r}{shown.model_dump_json()}{HAIKU!r}"
    key = (await models.find(HAIKU.spec.key, "cloud")).api_key
    assert key.get_secret_value() == SECRET


async def test_an_empty_field_keeps_the_key(models) -> None:
    model_id = await models.save(HAIKU)

    await models.save(_with(HAIKU, title="Other", api_key=None), model_id)

    spec = await models.find(HAIKU.spec.key, "cloud")
    assert spec.api_key.get_secret_value() == SECRET


@pytest.mark.parametrize(
    "change",
    [{"address": "https://other.example.com/v1"}, {"provider": "openai"}],
    ids=["address", "service"],
)
async def test_a_key_never_goes_to_another_service(models, change) -> None:
    """Otherwise a changed address would be enough to get somebody's key."""
    model_id = await models.save(_with(GATEWAY, api_key=SECRET))
    changed = _with(GATEWAY, api_key=None, **change)

    await models.save(changed, model_id)

    [shown] = await models.all()
    assert not shown.has_key


async def test_a_key_stays_when_only_the_region_changes(models) -> None:
    """It still goes to the same company."""
    model_id = await models.save(_with(AWS, api_key=SECRET))

    await models.save(_with(AWS, region=" EU-West-1 "), model_id)

    [shown] = await models.all()
    assert (shown.spec.region, shown.has_key) == ("eu-west-1", True)


async def test_without_an_encryption_key_nothing_is_stored(models, encryption) -> None:
    encryption.encryption_key = SecretStr("")

    assert await _problems(models.save(HAIKU)) == {"api_key": Problem.ENCRYPTION}
    # A model without a key does not need one.
    assert await models.save(GEMMA)


async def test_a_key_that_cannot_be_read_does_not_hide_the_page(
    models, encryption
) -> None:
    await models.save(HAIKU)
    encryption.encryption_key = SecretStr(Fernet.generate_key().decode())

    assert (await models.all())[0].has_key
    with pytest.raises(ModelError, match="Enter it again"):
        await models.find(HAIKU.spec.key, "cloud")


# ── Rules ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        (_with(AZURE, resource=""), {"resource": Problem.PLACE}),
        (
            _with(AZURE, resource="https://contoso.openai.azure.com"),
            {"resource": Problem.PLACE},
        ),
        (_with(AZURE, resource="x" * 65), {"resource": Problem.PLACE}),
        (_with(AWS, region="eu central"), {"region": Problem.PLACE}),
        (
            _with(GOOGLE, project="", region="a/b"),
            {"project": Problem.PLACE, "region": Problem.PLACE},
        ),
        (_with(GOOGLE, api_key="AIza"), {"api_key": Problem.ACCOUNT}),
        # The name of a deployment says nothing about its price.
        (_with(AZURE, model="our-deployment"), {"price": Problem.PRICE}),
        (
            _with(AWS, provider="aws-bedrock", model="openai.gpt-5.4"),
            {"model": Problem.NAME},
        ),
        (_with(HAIKU, model="  "), {"model": Problem.NAME}),
        (_with(HAIKU, model="two words"), {"model": Problem.NAME}),
        (_with(HAIKU, model="x" * 81), {"model": Problem.NAME}),
        # OpenRouter needs the name of the maker too.
        (_with(HAIKU, provider="openrouter"), {"model": Problem.NAME}),
        (_with(HAIKU, provider="clippy"), {"provider": Problem.PROVIDER}),
        (_with(HAIKU, title="x" * 81), {"title": Problem.TITLE}),
        (_with(GEMMA, address=""), {"address": Problem.ADDRESS}),
        (_with(GEMMA, address="localhost:11434"), {"address": Problem.ADDRESS}),
        (_with(GEMMA, address="http://[::1"), {"address": Problem.ADDRESS}),
        (_with(GEMMA, address="http://localhost:x/v1"), {"address": Problem.ADDRESS}),
        (_with(GEMMA, address=f"{OLLAMA}?a=b"), {"address": Problem.ADDRESS}),
        (
            _with(GATEWAY, address="https://me:pw@ai.example.com/v1"),
            {"address": Problem.ADDRESS},
        ),
        (
            _with(GATEWAY, address=f"https://ai.example.com/{'x' * 100}"),
            {"address": Problem.ADDRESS},
        ),
        # Everybody on the way could read the documents.
        (
            _with(GATEWAY, address="http://ai.example.com/v1"),
            {"address": Problem.NOT_ENCRYPTED},
        ),
        # The limit of a run would have no effect.
        (_with(GATEWAY, price=None), {"price": Problem.PRICE}),
        (_with(HAIKU, model="claude-unheard-of"), {"price": Problem.PRICE}),
    ],
)
async def test_a_model_that_cannot_work_is_refused(models, entry, expected) -> None:
    assert await _problems(models.save(entry)) == expected
    assert await models.all() == []


async def test_an_own_model_needs_no_price(models) -> None:
    await models.save(GEMMA)

    [gemma] = await models.all()
    assert (gemma.spec.price, gemma.list_price) == (None, None)


async def test_the_address_is_stored_in_one_form(models) -> None:
    """Otherwise the same model could be there twice."""
    await models.save(_with(GEMMA, address=f" {OLLAMA}/ ", model=" gemma3:12b "))

    assert (await models.all())[0].key == GEMMA.spec.key
    assert await _problems(models.save(GEMMA)) == {"model": Problem.KNOWN}


async def test_a_place_that_the_service_has_not_is_forgotten(models) -> None:
    await models.save(_with(HAIKU, address=OLLAMA, region="eu-central-1"))

    assert (await models.all())[0].key == HAIKU.spec.key


async def test_a_model_can_be_changed(models) -> None:
    await models.save(GEMMA)
    model_id = await models.save(HAIKU)

    await models.save(_with(HAIKU, model="claude-opus-5-6"), model_id)

    assert [each.title for each in await models.all()] == ["gemma3:12b", "Opus 5.6"]
    assert await _problems(models.save(GEMMA, model_id)) == {"model": Problem.KNOWN}


# ── Ollama ────────────────────────────────────────────────────────────────


async def test_ollama_says_which_models_it_has(models, httpserver) -> None:
    installed = [
        {"name": "qwen3:8b", "capabilities": ["completion", "tools"]},
        {"name": "gemma3:12b", "capabilities": ["completion"]},
        {"name": "bge-m3:latest", "capabilities": ["embedding"]},
        {"name": "gpt-oss:cloud", "remote_host": "https://ollama.com:443"},
        {"name": "older:1b"},
    ]
    httpserver.expect_request("/api/tags").respond_with_json({"models": installed})

    found = await models.installed(httpserver.url_for("/v1"))

    assert found == ["gemma3:12b", "older:1b", "qwen3:8b"]


async def test_without_a_server_no_models_are_suggested(models, httpserver) -> None:
    httpserver.expect_request("/api/tags").respond_with_data("<html>")

    assert await models.installed(httpserver.url_for("/v1")) == []
    assert await models.installed("http://localhost:1/v1") == []


async def test_only_an_own_server_is_asked(models, monkeypatch) -> None:
    """Otherwise the page could be used to look around in the network."""

    async def asked(_: str) -> list[str]:
        raise AssertionError

    monkeypatch.setattr("runewright_models.backend.services.installed_models", asked)

    assert await models.installed("http://10.0.0.7:11434/v1") == []


async def test_a_model_that_is_gone_cannot_be_changed(models) -> None:
    assert await _problems(models.save(HAIKU, 7)) == {"model": Problem.GONE}
    await models.delete(7)
    await models.switch(7, is_active=True)
