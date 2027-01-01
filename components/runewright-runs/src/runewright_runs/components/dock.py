"""The dock of the open project, with its dialogs."""

from typing import Any, Final

import reflex as rx
from runewright_ui import kit
from runewright_ui.addresses import page
from runewright_ui.language import text
from runewright_ui.timer import timer

from runewright_runs.components.dialogs import limit_dialog, new_run_dialog
from runewright_runs.state.control_state import ControlState
from runewright_runs.state.new_run_state import NewRunState
from runewright_runs.state.runs_state import RunsState

# These are variables of the browser here, which the type checker cannot see.
_DOCK: Final[Any] = RunsState.dock
_IS_LOADING: Final[Any] = RunsState.is_loading
_SECONDS: Final[Any] = RunsState.seconds


def _if(action: str, button: rx.Component) -> rx.Component:
    return rx.cond(_DOCK.actions.contains(action), button)


def _idle() -> rx.Component:
    start = kit.main_button(text("dock.start"), on_click=NewRunState.open_dialog)
    return kit.idle_dock(_if("new", start), line=_DOCK.line)


def _run() -> rx.Component:
    show = rx.redirect(page(f"/p/{RunsState.slug}/runs"))
    download = ControlState.download(_DOCK.run_id)
    open_run = text("dock.open")
    return kit.run_dock(
        _if("download", kit.second_button(text("run.download"), on_click=download)),
        _if("keep", kit.second_button(text("run.keep"), on_click=ControlState.end)),
        _if(
            "resume",
            kit.second_button(text("run.resume"), on_click=ControlState.resume),
        ),
        _if("retry", kit.main_button(text("run.retry"), on_click=ControlState.resume)),
        _if(
            "raise",
            kit.main_button(text("run.raise"), on_click=ControlState.ask_for_limit),
        ),
        _if(
            "open",
            rx.cond(
                _DOCK.state == "finished",
                kit.main_button(open_run, on_click=show),
                kit.second_button(open_run, on_click=show),
            ),
        ),
        state=_DOCK.state,
        title=_DOCK.title,
        line=_DOCK.line,
        steps=_DOCK.steps,
        count=_DOCK.count,
        cost=_DOCK.cost,
    )


def project_dock(*, is_run_page: bool) -> rx.Component:
    """What runs in the project. The page below keeps itself up to date with it.

    Args:
        is_run_page: The page Runs has all buttons itself, so it only needs the dock
            while another run works than the one that is open.
    """
    dock = rx.cond(_DOCK.state == "idle", _idle(), _run())
    is_needed: Any = RunsState.shows_other_run if is_run_page else ~_IS_LOADING
    return rx.fragment(
        rx.cond(is_needed, dock),
        new_run_dialog(),
        limit_dialog(),
        timer(seconds=_SECONDS, on_tick=RunsState.refresh),
    )
