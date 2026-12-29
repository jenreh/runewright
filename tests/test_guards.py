"""Every event checks on the server who sends it."""

import pkgutil
from importlib import import_module

import reflex as rx
import runewright_documents
import runewright_projects
import runewright_runs
import runewright_ui
from appkit_user.authentication.decorators import GUARD_ATTRIBUTE

from app.app import app  # noqa: F401

PACKAGES = (
    runewright_documents,
    runewright_projects,
    runewright_runs,
    runewright_ui,
)
OURS = ("app.", *(f"{package.__name__}." for package in PACKAGES))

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
    "ControlState.ask_for_limit",
    "ControlState.close_limit",
    "NewRunState.close",
    "NewRunState.choose_kind",
    "NewRunState.choose_passes",
    "NewRunState.toggle",
    "NewRunState.choose_all",
}


def _states(state: type[rx.State]) -> list[type[rx.State]]:
    below = [each for child in state.get_substates() for each in _states(child)]
    ours = state.__module__.startswith(OURS)
    return [state, *below] if ours else below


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
