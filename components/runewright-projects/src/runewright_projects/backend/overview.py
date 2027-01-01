"""What the page Projects says about each project and each person."""

from datetime import datetime
from hashlib import sha256
from math import cos, pi, sin
from typing import Final, NamedTuple

from runewright.base import DomainModel
from runewright_ui.texts import text

from runewright_projects.backend.models import Member, Project

_CIRCLES: Final = 12
_ROWS: Final = 6

_MINUTE: Final = 60
_HOUR: Final = 60 * _MINUTE
_DAY: Final = 24 * _HOUR


# ── Cards ────────────────────────────────────────────────────────────────


class Spot(NamedTuple):
    """The middle of a circle on a field of 460 by 190."""

    x: int
    y: int


def picture(slug: str, questions: int) -> list[Spot]:
    """Return the circle in the middle and one circle for each question.

    The address of the project decides where they are, so each project has its own
    picture, and it stays the same.
    """
    chance = [byte / 255 for byte in sha256(slug.encode()).digest()]
    middle = Spot(round(205 + 50 * chance[0]), round(90 + 10 * chance[1]))
    shown = min(questions, _CIRCLES)
    spots = [middle]
    for number in range(shown):
        turn, distance = chance[3 + 2 * number], chance[4 + 2 * number]
        angle = 2 * pi * (chance[2] + (number + 0.6 * turn) / shown)
        x = middle.x + (95 + 90 * distance) * cos(angle)
        y = middle.y + (42 + 28 * distance) * sin(angle)
        spots.append(Spot(round(x), round(y)))
    return spots


class Card(DomainModel):
    """A project, as the page shows it."""

    slug: str
    name: str
    summary: str
    state: str
    members: list[Member]
    middle: Spot
    circles: list[Spot]
    outline: str
    """The line from circle to circle, as the path of an SVG."""


def _summary(project: Project) -> str:
    if not project.documents:
        return _counted("projects.summary", len(project.questions))
    documents = _counted("documents.documents", project.documents)
    return f"{documents}, {_counted('documents.pages', project.pages)}"


def _card(project: Project, team: list[Member]) -> Card:
    middle, *circles = picture(project.slug, len(project.questions))
    return Card(
        slug=project.slug,
        name=project.name,
        summary=_summary(project),
        state=text("projects.no_run" if project.documents else "projects.next"),
        members=[member for member in team if member.project == project.slug],
        middle=middle,
        circles=circles,
        outline="M" + "L".join(f"{spot.x} {spot.y}" for spot in circles),
    )


def cards(projects: list[Project], team: list[Member]) -> list[Card]:
    """Return one card for each project, in the same order."""
    return [_card(project, team) for project in projects]


# ── Team ─────────────────────────────────────────────────────────────────


class Activity(DomainModel):
    """A line of "Your team"."""

    user_id: int
    person: str
    name: str
    """The person, or "You"."""
    what: str
    where: str


def activities(
    projects: list[Project], team: list[Member], me: int, now: datetime
) -> list[Activity]:
    """Return the news about each person of the *team* once.

    First come the people who have a project open, then the ones who joined last.
    """
    names = {project.slug: project.name for project in projects}

    def is_open(member: Member) -> bool:
        return bool(member.open_page) and member.user_id != me

    def news(member: Member) -> Activity:
        project = names[member.project]
        if is_open(member):
            what = text("team.open", page=text(f"tab.{member.open_page}"))
            where = text("team.now", project=project)
        else:
            verb = "are" if member.user_id == me else "is"
            what = text(f"team.{verb}.{member.role}")
            when = time_ago(member.joined, now)
            where = text("team.joined", project=project, when=when)
        return Activity(
            user_id=member.user_id,
            person=member.name,
            name=text("team.you") if member.user_id == me else member.name,
            what=what,
            where=where,
        )

    latest: dict[int, Member] = {}
    for member in sorted(team, key=lambda m: (is_open(m), m.joined), reverse=True):
        latest.setdefault(member.user_id, member)
    return [news(member) for member in latest.values()][:_ROWS]


# ── Words ────────────────────────────────────────────────────────────────


def _counted(key: str, number: int) -> str:
    return text(f"{key}.one") if number == 1 else text(f"{key}.many", count=number)


def time_ago(then: datetime, now: datetime) -> str:
    """Say when something was, see section 11 of the design system."""
    seconds = (now - then).total_seconds()
    if seconds < _MINUTE:
        return text("time.now")
    if seconds < _HOUR:
        return _counted("time.minutes", int(seconds // _MINUTE))
    if seconds < _DAY:
        return _counted("time.hours", int(seconds // _HOUR))
    if seconds < 2 * _DAY:
        return text("time.yesterday")
    return text("time.date", then=then)
