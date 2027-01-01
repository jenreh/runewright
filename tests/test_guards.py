"""Every event checks on the server who sends it."""

import pkgutil
from importlib import import_module

import reflex as rx
import runewright_documents
import runewright_models
import runewright_projects
import runewright_runs
import runewright_ui
from appkit_user.authentication.access import is_admin_state
from appkit_user.authentication.decorators import GUARD_ATTRIBUTE
from reflex.state import BaseState
from runewright_models.state.models_state import ModelsState

from runewright_app.main import app  # noqa: F401

PACKAGES = (
    runewright_documents,
    runewright_models,
    runewright_projects,
    runewright_runs,
    runewright_ui,
)
OURS = ("runewright_app.", *(f"{package.__name__}." for package in PACKAGES))

ONLY_THE_VIEW = {
    # These change what the page shows, and neither read nor write data.
    "GalleryState.set_dialog_open",
    "NewProjectState.add_question",
    "NewProjectState.open_dialog",
    "NewProjectState.close_dialog",
    "NewProjectState.choose_profile",
    "MembersState.invite_people",
    "MembersState.choose_project",
    "MembersState.ask_to_delete",
    "MembersState.close",
    "FrameState.search",
    "DocumentsState.show_more",
    "PreviewState.show_view",
    "PreviewState.zoom_in",
    "PreviewState.zoom_out",
    "UploadState.refuse",
    "UploadState.show_progress",
    "EditState.ask_for_subject",
    "EditState.ask_to_delete",
    "EditState.close",
    "ModelsState.search",
    "ModelsState.add",
    "ModelsState.edit",
    "ModelsState.close",
    "ModelsState.choose_provider",
    "ControlState.ask_for_limit",
    "ControlState.close_limit",
    "NewRunState.close",
    "NewRunState.choose_kind",
    "NewRunState.choose_passes",
    "NewRunState.choose_model",
    "NewRunState.toggle",
    "NewRunState.choose_all",
}


def _states(state: type[BaseState]) -> list[type[BaseState]]:
    below = [each for child in state.get_substates() for each in _states(child)]
    ours = state.__module__.startswith(OURS)
    return [state, *below] if ours else below


def test_only_administrators_get_to_the_models() -> None:
    """The session filter also refuses the events that only change the view."""
    assert is_admin_state(ModelsState)
    changes = ("load", "save", "switch", "remove", "look_for_installed")
    for name in changes:
        guard = getattr(ModelsState.event_handlers[name].fn, GUARD_ATTRIBUTE)
        assert guard == "requires_admin"


def test_every_event_needs_a_session() -> None:
    for package in PACKAGES:
        for module in pkgutil.walk_packages(package.__path__, f"{package.__name__}."):
            import_module(module.name)

    unguarded = {
        f"{state.__name__}.{name}"
        for state in _states(rx.State)
        for name, handler in state.event_handlers.items()
        if handler.fn.__module__ == state.__module__
        and not hasattr(handler.fn, GUARD_ATTRIBUTE)
    }

    assert unguarded == ONLY_THE_VIEW
