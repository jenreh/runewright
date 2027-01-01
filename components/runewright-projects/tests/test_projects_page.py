"""The page Projects has the parts of section 4.1 of the UI spec."""

import json

import pytest
from runewright_projects.components.projects_page import (
    invite_button,
    projects_page_content,
)
from runewright_ui.texts import LANGUAGES, text

PAGE = str(projects_page_content())


@pytest.mark.parametrize(
    "key",
    [
        "projects.title",
        "projects.start",
        "projects.start_hint",
        "projects.add",
        "projects.create",
        "projects.waiting",
        "projects.nothing_waits",
        "projects.team",
        "projects.delete_what",
    ],
)
def test_the_page_has_all_parts(key: str) -> None:
    assert text(key) in PAGE


def test_the_cloud_profile_names_no_provider() -> None:
    """An editor chooses the model of each run, so it can be any of them."""
    assert "Anthropic" not in PAGE
    assert text("projects.agreement") in PAGE


@pytest.mark.parametrize(
    "field", ["name", "questions", "languages", "customer_agreed", "email"]
)
def test_each_problem_is_shown_at_its_field(field: str) -> None:
    assert f"{field}_error_rx_state_" in PAGE


@pytest.mark.parametrize(
    "field", ["name", "question", "questions", "en", "de", "customer_agreed"]
)
def test_the_form_sends_the_fields_that_the_event_reads(field: str) -> None:
    assert f'name:"{field}"' in PAGE


def test_the_whole_card_is_the_link_to_the_project() -> None:
    card = PAGE[PAGE.index('"rw-project"') - 400 :]

    assert '"/documents"' in card
    assert card.index("rw-picture") < card.index("rw-project-text")


def test_the_progress_has_five_parts() -> None:
    assert PAGE.count('"data-done"') == 5


def test_the_progress_is_said_in_both_languages() -> None:
    for language in LANGUAGES:
        for step in ("none", "created"):
            sentence = text(f"projects.progress.{step}", language)
            assert json.dumps(sentence) in PAGE


def test_an_open_page_reads_the_team_again() -> None:
    assert "seconds:60" in PAGE


def test_the_header_of_the_page_invites_people() -> None:
    button = str(invite_button())

    assert text("projects.invite_people") in button
    assert text("projects.invite_hint") in button
