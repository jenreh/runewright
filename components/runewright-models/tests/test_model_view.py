"""What the page Models shows, and how it reads its form."""

from decimal import Decimal

import pytest
from runewright.models import PROVIDERS, Price
from runewright_models import LanguageModel, ModelEntry, ModelRefusedError, Problem
from runewright_models.backend.form import (
    Draft,
    draft_of,
    read_form,
    service_choices,
    service_of,
)
from runewright_models.backend.view import rows

HAIKU = ModelEntry(provider="anthropic", model="claude-haiku-5-5")
GEMMA = ModelEntry(
    provider="ollama", model="gemma3:12b", address="http://localhost:11434/v1"
)
AZURE = ModelEntry(provider="azure-openai", model="gpt-5-mini", resource="contoso")
GOOGLE = ModelEntry(
    provider="google-anthropic",
    model="claude-haiku-5-5",
    project="runes-1",
    region="europe-west1",
)


def _shown(entry: ModelEntry, **values: object) -> LanguageModel:
    known = {"id": 1, "spec": entry.spec, "title": entry.model, "receiver": "Somebody"}
    return LanguageModel.model_validate(known | values)


# ── Table ─────────────────────────────────────────────────────────────────


def test_a_row_says_what_a_model_is_and_who_gets_the_text() -> None:
    price = Price(input=Decimal("0.1"), output=Decimal("0.5"))
    [haiku] = rows([_shown(HAIKU, title="Haiku 5.5", list_price=price)], "", {})

    assert (haiku.title, haiku.model) == ("Haiku 5.5", "claude-haiku-5-5")
    assert (haiku.service, haiku.receiver) == ("Anthropic", "Somebody")
    [gemma] = rows([_shown(GEMMA, receiver="")], "", {})
    assert gemma.receiver == "Your own computers"


def test_a_row_says_which_price_counts() -> None:
    listed = Price(input=Decimal("0.1"), output=Decimal("0.5"))
    ours = Price(input=Decimal("0.075"), output=Decimal(12))
    priced = AZURE.model_copy(update={"price": ours})

    shown = rows(
        [
            _shown(HAIKU, list_price=listed),
            _shown(priced, list_price=listed),
            _shown(GEMMA, receiver=""),
        ],
        "",
        {},
    )

    assert [(each.price, each.price_from) for each in shown] == [
        ("$0.10 / $0.50", "List price"),
        ("$0.075 / $12.00", "Set here"),
        ("Free", ""),
    ]


def test_a_row_says_where_the_key_comes_from() -> None:
    def key(entry: ModelEntry, environ: dict[str, str], **values) -> tuple[str, bool]:
        [row] = rows([_shown(entry, **values)], "", environ)
        return row.key, row.is_key_missing

    variable = {"ANTHROPIC_API_KEY": "sk-secret"}
    assert key(HAIKU, {}, has_key=True) == ("Stored here", False)
    assert key(HAIKU, variable) == ("ANTHROPIC_API_KEY", False)
    assert key(HAIKU, {}) == ("ANTHROPIC_API_KEY is not set", True)
    # Google can also be signed in without a variable, and an own server needs no key.
    assert key(GOOGLE, {}) == ("Sign-in of the server", False)
    assert key(GEMMA, {}) == ("Not needed", False)


@pytest.mark.parametrize("query", ["haiku", " ANTHROPIC ", "claude"])
def test_the_filter_looks_at_every_name(query) -> None:
    both = [_shown(HAIKU, title="Haiku 5.5"), _shown(GEMMA, title="Own Gemma")]

    assert [each.title for each in rows(both, query, {})] == ["Haiku 5.5"]
    assert len(rows(both, "", {})) == 2


# ── Form ──────────────────────────────────────────────────────────────────


def test_the_form_becomes_a_model() -> None:
    entry = read_form(
        {
            "title": "Own Gemma",
            "provider": "ollama",
            "model": " gemma3:12b ",
            "address": "http://localhost:11434/v1",
            "api_key": "",
            "input_price": "0.5",
            "output_price": "1",
        }
    )

    assert (entry.title, entry.api_key) == ("Own Gemma", None)
    assert entry.spec.key == GEMMA.spec.key
    assert entry.price == Price(input=Decimal("0.5"), output=Decimal(1))


def test_without_prices_the_list_price_counts() -> None:
    form = {"provider": "anthropic", "model": "claude-haiku-5-5", "api_key": " sk "}
    entry = read_form(form | {"input_price": "", "output_price": ""})

    assert entry.price is None
    assert entry.api_key is not None
    assert entry.api_key.get_secret_value() == "sk"


@pytest.mark.parametrize(
    ("prices", "wrong"),
    [
        (("1", ""), "output_price"),
        (("", "1"), "input_price"),
        (("a", "1"), "input_price"),
        (("1", "-1"), "output_price"),
        (("NaN", "1"), "input_price"),
    ],
)
def test_one_price_is_not_enough(prices, wrong) -> None:
    form = {"provider": "anthropic", "model": "claude-haiku-5-5"}
    with pytest.raises(ModelRefusedError) as caught:
        read_form(
            form | dict(zip(("input_price", "output_price"), prices, strict=True))
        )

    assert caught.value.problems == {wrong: Problem.HALF_PRICE}


def test_an_unknown_service_is_left_to_the_rules() -> None:
    assert read_form({}).provider == ""


def test_the_dialog_begins_with_what_is_stored_but_not_with_the_key() -> None:
    price = Price(input=Decimal("0.5"), output=Decimal(1))
    known = _shown(
        AZURE.model_copy(update={"price": price}),
        title="gpt-5-mini",
        own_title="",
        has_key=True,
    )

    draft = draft_of(known)

    assert draft == Draft(
        provider="azure-openai",
        model="gpt-5-mini",
        resource="contoso",
        input_price="0.5",
        output_price="1",
        has_key=True,
    )


@pytest.mark.parametrize("name", PROVIDERS)
def test_each_service_says_what_it_needs(name) -> None:
    service = service_of(name)

    assert service.model_hint.endswith(f"{PROVIDERS[name].example}.")
    assert service.place == list(PROVIDERS[name].place)
    assert (PROVIDERS[name].variable or "need none") in service.key_hint


def test_the_list_names_each_maker_only_once() -> None:
    assert service_choices() == [
        {"value": "anthropic", "label": "Anthropic"},
        {"value": "openai", "label": "OpenAI"},
        {"value": "openrouter", "label": "OpenRouter"},
        {"value": "aws-bedrock", "label": "AWS"},
        {"value": "ollama", "label": "Ollama"},
        {"value": "compatible", "label": "OpenAI-compatible"},
    ]


CLAUDE = {
    "anthropic": "Anthropic",
    "azure-anthropic": "Azure",
    "aws-anthropic": "AWS",
    "google-anthropic": "Google Cloud",
}
GPT = {"openai": "OpenAI", "azure-openai": "Azure", "google-openai": "Google Cloud"}


@pytest.mark.parametrize(
    ("name", "choice", "hosts"),
    [(name, "anthropic", CLAUDE) for name in CLAUDE]
    + [(name, "openai", GPT) for name in GPT],
)
def test_a_maker_asks_where_its_models_run(name, choice, hosts) -> None:
    service = service_of(name)

    assert service.choice == choice
    assert {each["value"]: each["label"] for each in service.hosts} == hosts


@pytest.mark.parametrize("name", ["openrouter", "aws-bedrock", "ollama", "compatible"])
def test_a_service_in_one_place_has_no_switch(name) -> None:
    assert (service_of(name).choice, service_of(name).hosts) == (name, [])


def test_a_new_ollama_model_begins_with_the_usual_address() -> None:
    assert service_of("ollama").address == "http://localhost:11434/v1"
    assert service_of("compatible").address == ""
