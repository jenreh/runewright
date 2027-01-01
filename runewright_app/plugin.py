"""The plugin object for appkit-host. Its functions import settings and pages."""

from collections.abc import Sequence
from importlib.metadata import version

from appkit_apps import AppContext, AppPlugin, Page
from appkit_apps.plugin import Lifespan
from fastapi import APIRouter
from runewright_ui.addresses import SLUG

from runewright_app.configuration import RunewrightConfig
from runewright_app.roles import ACCESS_ROLE, ALL_ROLES


def _pages(context: AppContext) -> Sequence[Page]:
    from runewright_app.pages import create_pages

    return create_pages(is_alone=not context.root)


def _routers(_context: AppContext) -> Sequence[APIRouter]:
    from runewright_documents.api import router

    return [router]


def _lifespans(context: AppContext) -> Sequence[Lifespan]:
    from runewright_app.services import services

    settings = context.settings_as(RunewrightConfig)
    return [lambda: services(settings.below(context.data_dir))]


def _stylesheets(_context: AppContext) -> Sequence[str]:
    from runewright_ui.design.styles import RULES, TOKENS

    return [TOKENS, RULES]


plugin = AppPlugin(
    slug=SLUG,
    name="Runewright",
    description="Ontologien aus Dokumenten",
    icon="hexagon",
    favicon="runewright_app:icon.svg",
    version=version("runewright"),
    contract_version=1,
    packages=(
        "runewright_app",
        "runewright_documents",
        "runewright_models",
        "runewright_projects",
        "runewright_runs",
        "runewright_ui",
    ),
    access_role=ACCESS_ROLE.name,
    roles=ALL_ROLES,
    config_model=RunewrightConfig,
    migrations="runewright_app:migrations",
    pages=_pages,
    routers=_routers,
    lifespans=_lifespans,
    stylesheets=_stylesheets,
)
