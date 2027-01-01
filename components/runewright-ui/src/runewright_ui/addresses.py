"""Where the pages and REST routes of Runewright are on this server.

Alone, they start at the top. In appkit-host, they are below ``/runewright``.
"""

from typing import Final

from appkit_apps import context_of
from appkit_auth.public_path import strip_public_prefix

SLUG: Final = "runewright"


def page(path: str) -> str:
    """Return the address of a page for links and redirects."""
    return context_of(SLUG).route(path)


def file_route(path: str) -> str:
    """Return the address of a REST route."""
    return context_of(SLUG).api_route(path)


def place(address: str) -> str:
    """Return the path of a page inside of Runewright from the one in the browser."""
    return strip_public_prefix(address).removeprefix(context_of(SLUG).root)
