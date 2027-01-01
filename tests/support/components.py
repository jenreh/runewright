"""Walk through the components of a page and read what they do."""

from collections.abc import Iterator

import reflex as rx
from reflex.event import EventChain, EventSpec


def walk(component: rx.Component) -> Iterator[rx.Component]:
    """Yield a component and everything below it."""
    yield component
    for child in component.children:
        assert isinstance(child, rx.Component)
        yield from walk(child)


def first_event(component: rx.Component, trigger: str) -> EventSpec:
    """Return the first event that *trigger* starts on a component."""
    chain = component.event_triggers[trigger]
    assert isinstance(chain, EventChain)
    event = chain.events[0]
    assert isinstance(event, EventSpec)
    return event
