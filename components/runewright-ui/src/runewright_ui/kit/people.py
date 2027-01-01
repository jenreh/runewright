"""The people who belong to a project or have it open."""

from collections.abc import Sequence
from typing import Any, Final, Literal, Protocol

import appkit_mantine as mn
import reflex as rx

from runewright_ui.design.tokens import PEOPLE
from runewright_ui.language import text
from runewright_ui.texts import Language

_SHOWN: Final = 3

type Size = Literal[24, 28, 30, 34]


class Person(Protocol):
    """What a circle needs to know about a person."""

    @property
    def user_id(self) -> int: ...
    @property
    def name(self) -> str: ...


def person(
    name: str | rx.Var[str], user_id: int | rx.vars.NumberVar[int], size: Size = 30
) -> rx.Component:
    """The initials of a person. The color depends only on the account."""
    color = (user_id - 1) % len(PEOPLE) + 1
    return mn.tooltip(
        mn.avatar(
            name=name,
            size=size,
            class_name=f"rw-person rw-person-{size}",
            style={"--person": f"var(--rw-person-{color})"},
            custom_attrs={"role": "img", "aria-label": name},
        ),
        label=name,
    )


def people(
    members: Sequence[Person] | rx.vars.ArrayVar[Any], language: Language | None = None
) -> rx.Component:
    """Initials of at most three people, and the number of the others."""

    def circle(member: Any) -> rx.Component:
        return person(member.name, member.user_id)

    def rest(more: int | rx.vars.NumberVar[Any]) -> rx.Component:
        return rx.el.span(text("people.more", language, count=more))

    if isinstance(members, rx.vars.ArrayVar):
        more = members.length() - _SHOWN
        shown = [rx.foreach(members[:_SHOWN], circle), rx.cond(more > 0, rest(more))]
    else:
        more = len(members) - _SHOWN
        shown = [circle(member) for member in members[:_SHOWN]]
        shown += [rest(more)] if more > 0 else []
    return rx.el.span(*shown, class_name="rw-people")
