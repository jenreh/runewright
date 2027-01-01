"""The migrations create exactly the tables that the code uses."""

import importlib.util
from collections.abc import Iterator
from itertools import pairwise
from pathlib import Path
from types import ModuleType

import pytest
import sqlalchemy as sa
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.operations import Operations
from runewright_documents import DocumentEntity, RecordEntity
from runewright_models import LanguageModelEntity
from runewright_projects import MemberEntity, ProjectEntity
from runewright_runs import RunEntity, RunReadingEntity

VERSIONS = Path(__file__).parents[1] / "runewright_app/migrations/versions"
TABLES = {
    entity.__tablename__
    for entity in (
        ProjectEntity,
        MemberEntity,
        DocumentEntity,
        RecordEntity,
        RunEntity,
        RunReadingEntity,
        LanguageModelEntity,
    )
}


def _migration(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, VERSIONS / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROJECTS = _migration("2026_12_28_projects")
QUESTIONS = _migration("2026_12_28_project_questions")
DOCUMENTS = _migration("2026_12_28_documents")
RUNS = _migration("2026_12_28_runs")
MODELS = _migration("2026_12_29_language_models")
ALL = (PROJECTS, QUESTIONS, DOCUMENTS, RUNS, MODELS)


def _only_ours(obj, name, type_, reflected, compare_to) -> bool:
    return type_ != "table" or name in TABLES


@pytest.fixture
def context() -> Iterator[MigrationContext]:
    with sa.create_engine("sqlite://").connect() as connection:
        context = MigrationContext.configure(
            connection, opts={"include_object": _only_ours, "compare_type": True}
        )
        with Operations.context(context):
            yield context


def test_the_migrations_create_the_tables_of_the_code(context) -> None:
    for migration in ALL:
        migration.upgrade()
    assert compare_metadata(context, ProjectEntity.metadata) == []
    # Every server creates the tables for signing in itself.
    assert set(sa.inspect(context.connection).get_table_names()) == TABLES

    for migration in reversed(ALL):
        migration.downgrade()
    assert not TABLES & set(sa.inspect(context.connection).get_table_names())


def test_the_app_starts_without_models(context) -> None:
    """An administrator adds each one, because each one sends text somewhere."""
    for migration in ALL:
        migration.upgrade()

    count = sa.select(sa.func.count()).select_from(LanguageModelEntity)
    assert context.connection.scalar(count) == 0


def test_the_migrations_have_an_order() -> None:
    for earlier, later in pairwise(ALL):
        assert later.down_revision == earlier.revision


def test_an_older_project_keeps_its_question(context) -> None:
    PROJECTS.upgrade()
    context.connection.execute(
        sa.text(
            "INSERT INTO projects"
            " (slug, name, question, languages, profile, customer_agreed)"
            " VALUES ('fans', 'Fans', 'Which rooms?', '[\"en\"]', 'local', 0)"
        )
    )

    QUESTIONS.upgrade()
    read = sa.select(ProjectEntity.questions)
    assert context.connection.scalar(read) == ["Which rooms?"]

    QUESTIONS.downgrade()
    question = sa.text("SELECT question FROM projects")
    assert context.connection.scalar(question) == "Which rooms?"
