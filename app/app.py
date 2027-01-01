import sys
from hashlib import sha256
from pathlib import Path

import reflex as rx
from appkit_commons.middleware import (
    ForceHTTPSMiddleware,
    SecurityHeadersMiddleware,
    trusted_proxy_hosts_from_env,
)
from appkit_commons.registry import service_registry
from appkit_user.authentication import add_session_guard, install_session_filter
from appkit_user.authentication.pages import (  # noqa: F401
    azure_oauth_callback_page,
    github_oauth_callback_page,
)
from appkit_user.authentication.templates import authenticated_page
from appkit_user.user_management.pages import (
    create_password_reset_confirm_page,
    create_password_reset_request_page,
    create_welcome_page,
)
from fastapi import FastAPI
from runewright_documents import DocumentFiles, DocumentService, document_repo
from runewright_documents.api import router as documents_router
from runewright_documents.pages import create_documents_page
from runewright_models import ModelService
from runewright_models.pages import create_models_page
from runewright_projects import ProjectService
from runewright_projects.pages import create_projects_page
from runewright_runs import RunService
from runewright_runs.backend.connection import Models
from runewright_runs.backend.program import keep_running
from runewright_runs.pages import create_runs_page
from runewright_ui.design.theme import set_runewright_theme
from runewright_ui.language import SpeakLanguage
from starlette.types import ASGIApp

from app.components.frame import LOADS, app_frame, project_frame
from app.components.templates import public_layout
from app.configuration import configure
from app.navigation import Tab
from app.pages.design import add_design_page
from app.pages.login import login_page  # noqa: F401
from app.pages.profile import profile_page  # noqa: F401
from app.pages.project_tabs import add_unbuilt_pages
from app.pages.users import users_page  # noqa: F401
from app.runs import ProjectDocuments
from app.styles import base_stylesheets

create_password_reset_request_page(public_layout)
create_password_reset_confirm_page(public_layout)
# Users who wait for an admin to approve their account are sent here.
create_welcome_page(public_layout)
add_design_page()
# appkit sends a person to "/" after signing in.
authenticated_page(
    route="/",
    # ty takes the event for a plain method.
    on_load=rx.redirect("/projects"),  # ty: ignore[invalid-argument-type]
)(rx.fragment)
create_projects_page(app_frame)
create_models_page(app_frame)
create_documents_page(
    project_frame(Tab.DOCUMENTS),
    on_load=LOADS,
    max_bytes=configure().app.documents.max_bytes,
)
create_runs_page(project_frame(Tab.RUNS), on_load=LOADS)
add_unbuilt_pages()


def _initialize_services() -> None:
    """Register the services in the order in which they need each other."""
    settings = configure().app
    files = DocumentFiles(settings.documents.folder, settings.documents.max_bytes)
    models = ModelService(local_hosts=settings.runs.local_hosts)
    answers = Models(models, settings.runs)

    def delete_files(project_id: int) -> None:
        files.delete_project(project_id)
        answers.delete_project(project_id)

    projects = ProjectService(
        before_delete=delete_files,
        count_documents=document_repo.count_by_project,
    )
    runs = RunService(
        ProjectDocuments(),
        names=projects.names,
        models=models,
        cost_limit=settings.runs.cost_limit,
    )
    documents = DocumentService(
        files,
        max_files=settings.documents.max_files,
        before_delete=runs.forget_document,
    )
    for service in (projects, models, runs, documents):
        service_registry().register(service)


_initialize_services()


def add_https_middleware(asgi_app: ASGIApp) -> ASGIApp:
    """Correct the scheme behind the proxy and add the security response headers."""
    return ForceHTTPSMiddleware(
        SecurityHeadersMiddleware(asgi_app),
        trusted_hosts=trusted_proxy_hosts_from_env(),
    )


# The theme goes into the provider around every page, so it is set before the app.
set_runewright_theme()

api = FastAPI()
api.include_router(documents_router)

# A browser keeps a tab icon per address, also one it saved for another app on the
# same host and port. An address that follows the content makes it load this one.
favicon = Path(__file__).parent.parent / "assets" / "favicon.ico"
favicon_url = rx.config.get_config().prepend_frontend_path(
    f"/favicon.ico?v={sha256(favicon.read_bytes()).hexdigest()[:8]}"
)

app = rx.App(
    stylesheets=base_stylesheets,
    # The link also covers a frontend_path, where the browser's own guess of
    # /favicon.ico misses the icon.
    head_components=[rx.el.link(rel="icon", href=favicon_url)],
    # The session guard sits inside the scheme correction, so it already sees the
    # corrected scheme when it issues a redirect.
    api_transformer=[api, add_session_guard, add_https_middleware],
)
install_session_filter(app)
app.add_middleware(SpeakLanguage())
if configure().app.runs.starts_worker:
    app.register_lifespan_task(
        keep_running, command=[sys.executable, "-m", "app.worker"]
    )
