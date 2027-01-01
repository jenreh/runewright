"""All pages of Runewright."""

from functools import partial
from typing import Final

import reflex as rx
from appkit_apps import Page
from reflex.utils.exec import is_prod_mode
from runewright_documents.pages import create_documents_page
from runewright_models.pages import create_models_page
from runewright_projects.pages import create_projects_page
from runewright_runs.pages import create_runs_pages
from runewright_ui.addresses import page
from runewright_ui.design.gallery import gallery
from runewright_ui.texts import text

from runewright_app.components.frame import (
    LOADS,
    app_frame,
    project_frame,
    unbuilt_view,
)
from runewright_app.navigation import Tab

_UNBUILT: Final = [tab for tab in Tab if tab not in {Tab.DOCUMENTS, Tab.RUNS}]
"""A later version adds these pages. The others come from a package of their own."""


def create_pages(*, is_alone: bool) -> list[Page]:
    """Return the pages, and in development of Runewright alone also ``/design``."""
    pages = [
        # A person comes here after signing in, or from the start page of a host.
        Page(
            route="/",
            title="Runewright",
            content=rx.fragment,
            on_load=[rx.redirect(page("/projects"))],
        ),
        create_projects_page(app_frame),
        create_models_page(app_frame),
        create_documents_page(project_frame(Tab.DOCUMENTS), on_load=LOADS),
        *create_runs_pages(project_frame(Tab.RUNS), on_load=LOADS),
        *(
            Page(
                route=f"/p/[project_slug]/{tab}",
                title=text(f"tab.{tab}"),
                content=partial(unbuilt_view, tab),
                template=project_frame(tab),
                on_load=LOADS,
            )
            for tab in _UNBUILT
        ),
    ]
    if is_alone and not is_prod_mode():
        pages.append(
            Page(
                route="/design",
                title="Design system",
                content=gallery,
                template=app_frame,
            )
        )
    return pages
