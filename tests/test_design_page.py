"""The page /design exists only in development and needs a session."""

import pytest

from app.pages import design


@pytest.fixture
def routes(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Routes that were added with the decorator for pages with a session."""
    added: list[str] = []

    def fake_page(route: str, **_: object) -> object:
        added.append(route)
        return lambda page: page

    monkeypatch.setattr(design, "authenticated_page", fake_page)
    return added


def test_the_page_exists_in_development(
    monkeypatch: pytest.MonkeyPatch, routes: list[str]
) -> None:
    monkeypatch.setattr(design, "is_prod_mode", lambda: False)

    design.add_design_page()

    assert routes == ["/design"]


def test_the_page_does_not_exist_in_production(
    monkeypatch: pytest.MonkeyPatch, routes: list[str]
) -> None:
    monkeypatch.setattr(design, "is_prod_mode", lambda: True)

    design.add_design_page()

    assert routes == []
