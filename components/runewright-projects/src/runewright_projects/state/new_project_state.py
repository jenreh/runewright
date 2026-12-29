"""The questions and the form for a new project."""

import logging
from collections.abc import AsyncGenerator
from typing import Any

import reflex as rx
from appkit_user.authentication.decorators import is_authenticated
from pydantic import ValidationError
from reflex.event import EventSpec
from runewright_ui.texts import LANGUAGES, text

from runewright_projects.backend.models import (
    ENOUGH_QUESTIONS,
    LONGEST_QUESTION,
    NewProject,
)
from runewright_projects.state.projects_state import ProjectsState

logger = logging.getLogger(__name__)


class NewProjectState(ProjectsState):
    """A new project: first its questions, then the dialog for the rest."""

    questions: list[str] = []
    is_created: bool = False
    """Whether these questions already have their project."""

    is_dialog_open: bool = False
    is_saving: bool = False
    profile: str = "local"

    name_error: str = ""
    questions_error: str = ""
    languages_error: str = ""
    customer_agreed_error: str = ""

    @rx.var
    def last_questions(self) -> list[dict[str, str]]:
        """The last two questions with their numbers."""
        numbered = list(enumerate(self.questions, 1))
        return [{"number": str(n), "text": each} for n, each in numbered[-2:]]

    @rx.var
    def question_lines(self) -> str:
        """All questions, one per line."""
        return "\n".join(self.questions)

    @rx.var
    def is_ready(self) -> bool:
        """Whether there are enough questions for a new project."""
        return len(self.questions) >= ENOUGH_QUESTIONS and not self.is_created

    @rx.var
    def progress(self) -> str:
        """How far the new project is."""
        count = len(self.questions)
        if self.is_created:
            step = "created"
        elif self.is_ready:
            step = "ready"
        else:
            step = "some" if count else "none"
        return text(f"projects.progress.{step}", count=count, enough=ENOUGH_QUESTIONS)

    @rx.event
    def add_question(self, form: dict[str, Any]) -> None:
        """Note a question for the next project."""
        question = str(form.get("question", "")).strip()[:LONGEST_QUESTION]
        if not question:
            return
        if self.is_created:
            self.questions, self.is_created = [], False
        self.questions.append(question)

    @rx.event
    def open_dialog(self) -> None:
        """Ask for what a project needs besides its questions."""
        self.is_dialog_open = True
        self.profile = "local"
        self._show_errors({})

    @rx.event
    def close_dialog(self) -> None:
        """Close the dialog. The questions stay."""
        self.is_dialog_open = False

    @rx.event
    def choose_profile(self, profile: str) -> None:
        """Choose where the model runs."""
        self.profile = profile
        self._show_errors({})

    @rx.event
    @is_authenticated
    async def create(self, form: dict[str, Any]) -> AsyncGenerator[EventSpec | None]:
        """Create a project. Its card appears on the page."""
        if not self.is_dialog_open:
            return  # The first of two clicks has already created it.
        new = self._check(form)
        if new is None:
            return
        self.is_saving = True
        yield
        try:
            await self._service.create(self.user_id, new)
            self.questions, self.is_created = new.questions, True
            self.is_dialog_open = False
            await self._load()
        except Exception:
            logger.exception("Failed to create a project")
            yield rx.toast.error(text("error.save"))
        finally:
            self.is_saving = False

    def _check(self, form: dict[str, Any]) -> NewProject | None:
        """Return the project of the *form*, or show what is wrong at each field."""
        errors: dict[str, str] = {}
        new = None
        lines = str(form.get("questions", "")).splitlines()
        try:
            new = NewProject(
                name=form.get("name", ""),
                questions=[line for line in lines if line.strip()],
                languages=[each for each in LANGUAGES if form.get(each)],
                profile=self.profile,  # ty: ignore[invalid-argument-type]
                customer_agreed=bool(form.get("customer_agreed")),
            )
        except ValidationError as error:
            # Only the rule about the agreement belongs to no single field.
            fields = [each["loc"] or ("customer_agreed",) for each in error.errors()]
            errors = {
                str(field): text(f"projects.problem.{field}") for field, *_ in fields
            }
        self._show_errors(errors)
        return new

    def _show_errors(self, errors: dict[str, str]) -> None:
        self.name_error = errors.get("name", "")
        self.questions_error = errors.get("questions", "")
        self.languages_error = errors.get("languages", "")
        self.customer_agreed_error = errors.get("customer_agreed", "")
