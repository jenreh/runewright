"""Every address starts at the place where the server shows Runewright."""

from collections.abc import Iterator
from dataclasses import replace

import pytest
from appkit_apps import activate, context_of
from runewright_ui import addresses


@pytest.fixture
def in_a_host() -> Iterator[None]:
    alone = context_of(addresses.SLUG)
    activate(replace(alone, root="/runewright"))
    yield
    activate(alone)


def test_alone_the_pages_start_at_the_top() -> None:
    assert addresses.page("/projects") == "/projects"
    assert addresses.file_route("/projects/a/file") == "/api/projects/a/file"
    assert addresses.place("/p/a/runs") == "/p/a/runs"


def test_in_a_host_everything_is_below_the_app(in_a_host: None) -> None:
    assert addresses.page("/projects") == "/runewright/projects"
    assert addresses.file_route("/a/file") == "/runewright/api/a/file"
    assert addresses.place("/runewright/p/a/runs") == "/p/a/runs"
