"""The page /design exists only in development of Runewright alone."""

import pytest

from runewright_app import pages


@pytest.mark.parametrize(
    ("is_alone", "is_prod", "exists"),
    [(True, False, True), (True, True, False), (False, False, False)],
)
def test_the_page_is_for_developers(
    monkeypatch: pytest.MonkeyPatch, *, is_alone: bool, is_prod: bool, exists: bool
) -> None:
    monkeypatch.setattr(pages, "is_prod_mode", lambda: is_prod)

    routes = [page.route for page in pages.create_pages(is_alone=is_alone)]

    assert ("/design" in routes) == exists
