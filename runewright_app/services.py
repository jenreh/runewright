"""What works behind the pages: the services, and the program that carries out runs."""

import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from appkit_commons.registry import service_registry
from runewright_documents import DocumentFiles, DocumentService, document_repo
from runewright_models import ModelService
from runewright_projects import ProjectService
from runewright_runs import RunService
from runewright_runs.backend.connection import Models
from runewright_runs.backend.program import keep_running

from runewright_app.configuration import RunewrightConfig
from runewright_app.runs import ProjectDocuments
from runewright_app.worker import FROM_APP, write_settings


def register_services(settings: RunewrightConfig) -> None:
    """Register the services in the order in which they need each other."""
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


@asynccontextmanager
async def services(settings: RunewrightConfig) -> AsyncGenerator[None]:
    """Keep everything ready as long as the server runs."""
    register_services(settings)
    if not settings.runs.starts_worker:
        yield
        return
    command = [sys.executable, "-m", "runewright_app.worker", FROM_APP]
    async with keep_running(command, message=write_settings(settings.runs)):
        yield
