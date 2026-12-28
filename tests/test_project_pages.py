"""The pages of the projects are in the app, and it knows where the data is."""

import pytest
from appkit_commons.registry import service_registry
from appkit_user.authentication.route_access import is_public_route
from reflex_base.registry import RegistrationContext
from runewright_projects import ProjectService

from app.app import app  # noqa: F401
from app.navigation import Tab

PAGES = {
    options.get("route"): options
    for _, options in RegistrationContext.ensure_context().decorated_pages
}


@pytest.mark.parametrize(
    "route", ["/", "/projects", *(f"/p/[project_slug]/{tab}" for tab in Tab)]
)
def test_a_page_exists_and_needs_a_session(route: str) -> None:
    assert route in PAGES
    assert not is_public_route(route)


def test_the_documents_are_a_page_of_their_own() -> None:
    page = PAGES[f"/p/[project_slug]/{Tab.DOCUMENTS}"]

    assert "load_page" in str(page["on_load"])
    assert "refresh" in str(page["on_load"]), "the frame reads its own data"
    assert "load_page" not in str(PAGES[f"/p/[project_slug]/{Tab.RUNS}"]["on_load"])


def test_after_signing_in_a_person_comes_to_the_projects() -> None:
    assert "/projects" in str(PAGES["/"]["on_load"])
    assert "/index" not in PAGES


def test_the_app_registers_the_service_for_projects() -> None:
    assert isinstance(service_registry().get(ProjectService), ProjectService)
