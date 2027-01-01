"""Names, addresses and rules of projects."""

import re
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError
from runewright.project import Project as ProjectFile
from runewright_projects.backend.models import (
    Member,
    NewProject,
    Project,
    Role,
    free_slug,
)
from runewright_projects.backend.overview import (
    activities,
    cards,
    picture,
    time_ago,
)
from runewright_ui.texts import speak

QUESTIONS = [f"Which machines stand in room {number}?" for number in range(1, 6)]
VALUES = {
    "name": "Pump station",
    "questions": QUESTIONS,
    "languages": ["en"],
    "profile": "local",
}


def test_a_role_covers_the_ones_below_it() -> None:
    assert [r for r in Role if r.covers(Role.EDITOR)] == [Role.EDITOR, Role.OWNER]


@pytest.mark.parametrize(
    ("name", "slug"),
    [
        ("Pump station", "pump-station"),
        ("  Kälte & Klima, Größe 2 ", "kaelte-klima-groesse-2"),
        ("Café №5", "cafe-no5"),
        ("2. Halle", "project-2-halle"),
        ("日本", "project"),
        ("x" * 80, "x" * 40),
        ("a" * 39 + " b", "a" * 39),
    ],
)
def test_the_address_of_a_project_comes_from_its_name(name: str, slug: str) -> None:
    assert free_slug(name, taken=set()) == slug
    pattern = ProjectFile.model_fields["name"].metadata[0].pattern
    assert re.match(pattern, slug), "the command line has to accept it too"


def test_a_taken_address_gets_a_number() -> None:
    assert free_slug("Pump", taken={"pump", "pump-2"}) == "pump-3"


def test_a_cloud_project_needs_the_agreement_of_the_customer() -> None:
    with pytest.raises(ValidationError, match="agreed"):
        NewProject.model_validate(VALUES | {"profile": "cloud"})

    agreed = VALUES | {"profile": "cloud", "customer_agreed": True}
    assert NewProject.model_validate(agreed).profile == "cloud"


@pytest.mark.parametrize(
    "missing",
    [
        {"name": "  "},
        {"languages": []},
        {"questions": QUESTIONS[:4]},
        {"questions": [*QUESTIONS[:4], "  "]},
        {"questions": [*QUESTIONS[:4], "x" * 501]},
        {"questions": QUESTIONS * 21},
    ],
)
def test_a_project_needs_a_name_five_questions_and_a_language(missing: dict) -> None:
    with pytest.raises(ValidationError):
        NewProject.model_validate(VALUES | missing)


NOW = datetime(2026, 12, 28, 12, tzinfo=UTC)


def _project(slug: str, name: str, questions: list[str] = QUESTIONS) -> Project:
    return Project(
        slug=slug,
        name=name,
        questions=questions,
        languages=["en"],
        profile="local",
        role=Role.OWNER,
    )


def _member(project: str, user_id: int, name: str, **values: object) -> Member:
    return Member.model_validate(
        {
            "project": project,
            "user_id": user_id,
            "name": name,
            "email": f"{user_id}@x.test",
            "role": Role.OWNER,
            "joined": NOW - timedelta(days=user_id),
            "open_page": "",
            **values,
        }
    )


def test_a_card_has_the_members_of_its_project() -> None:
    projects = [_project("pumps", "Pumps"), _project("fans", "Fans", QUESTIONS[:1])]
    team = [
        _member("pumps", 1, "Jo F."),
        _member("fans", 1, "Jo F."),
        _member("pumps", 2, "Aiko R."),
    ]

    pumps, fans = cards(projects, team)

    assert (pumps.slug, pumps.name) == ("pumps", "Pumps")
    assert pumps.summary == "5 questions, no documents yet"
    assert [m.name for m in pumps.members] == ["Jo F.", "Aiko R."]
    assert fans.summary == "1 question, no documents yet"
    assert [m.name for m in fans.members] == ["Jo F."]


@pytest.mark.parametrize(
    ("documents", "pages", "summary", "state"),
    [
        (0, 0, "5 questions, no documents yet", "Documents come next"),
        (1, 1, "1 document, 1 page", "No run yet"),
        (5, 263, "5 documents, 263 pages", "No run yet"),
    ],
)
def test_a_card_says_what_the_project_has(
    documents: int, pages: int, summary: str, state: str
) -> None:
    project = _project("pumps", "Pumps").model_copy(
        update={"documents": documents, "pages": pages}
    )

    [card] = cards([project], [])

    assert (card.summary, card.state) == (summary, state)


@pytest.mark.parametrize("count", [1, 5, 12, 100])
def test_a_picture_has_one_circle_for_each_question(count: int) -> None:
    middle, *circles = picture("pumps", count)

    assert len(circles) == min(count, 12)
    for spot in (middle, *circles):
        assert 20 <= spot.x <= 440
        assert 20 <= spot.y <= 170
    far = [abs(c.x - middle.x) + abs(c.y - middle.y) for c in circles]
    assert min(far) > 30, "no circle is on top of the one in the middle"


def test_the_picture_of_a_project_never_changes() -> None:
    assert picture("pumps", 5) == picture("pumps", 5)
    assert picture("pumps", 5) != picture("fans", 5)


def test_the_team_shows_who_is_here_and_who_joined_last() -> None:
    projects = [_project("pumps", "Pumps")]
    team = [
        _member("pumps", 1, "Jo F."),
        _member("pumps", 2, "Aiko R.", role=Role.READER, open_page="documents"),
        _member("pumps", 3, "Tom B.", role=Role.EDITOR, joined=NOW),
    ]

    lines = [(a.name, a.what, a.where) for a in activities(projects, team, 1, NOW)]

    assert lines == [
        ("Aiko R.", "has Documents open", "Pumps, now"),
        ("Tom B.", "is an editor", "Pumps, joined just now"),
        ("You", "are an owner", "Pumps, joined yesterday"),
    ]


def test_the_team_has_each_person_once() -> None:
    projects = [_project("pumps", "Pumps"), _project("fans", "Fans")]
    team = [
        _member("pumps", 2, "Aiko R."),
        _member("fans", 2, "Aiko R.", joined=NOW),
    ]

    assert [a.where for a in activities(projects, team, 1, NOW)] == [
        "Fans, joined just now"
    ]


def test_the_own_open_page_is_no_news() -> None:
    projects = [_project("pumps", "Pumps")]
    team = [_member("pumps", 1, "Jo F.", open_page="documents")]

    you = activities(projects, team, 1, NOW)[0]
    assert (you.name, you.what) == ("You", "are an owner")
    assert you.person == "Jo F.", "the circle still has the initials of the person"


def test_the_team_stays_short() -> None:
    projects = [_project("pumps", "Pumps")]
    team = [_member("pumps", number, f"Person {number}") for number in range(1, 20)]

    shown = activities(projects, team, 1, NOW)

    assert [each.user_id for each in shown] == [1, 2, 3, 4, 5, 6]


@pytest.mark.parametrize(
    ("ago", "words"),
    [
        (timedelta(seconds=-5), "just now"),
        (timedelta(seconds=59), "just now"),
        (timedelta(minutes=1), "1 minute ago"),
        (timedelta(minutes=4), "4 minutes ago"),
        (timedelta(hours=1), "1 hour ago"),
        (timedelta(hours=23), "23 hours ago"),
        (timedelta(hours=24), "yesterday"),
        (timedelta(hours=48), "26 December 2026"),
    ],
)
def test_a_recent_time_is_said_in_words(ago: timedelta, words: str) -> None:
    assert time_ago(NOW - ago, NOW) == words


def test_an_old_date_is_written_as_the_language_does() -> None:
    then = datetime(2026, 3, 5, tzinfo=UTC)
    try:
        speak("de")
        assert time_ago(then, datetime(2026, 9, 1, tzinfo=UTC)) == "05.03.2026"
    finally:
        speak("en")
