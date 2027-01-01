"""The page Runs: what the program does now, what it costs and what it has found."""

from typing import Any, Final

import appkit_mantine as mn
import reflex as rx
from reflex_components_core.react_router import link
from runewright_ui import kit
from runewright_ui.addresses import page
from runewright_ui.language import text

from runewright_runs.components.steps import steps
from runewright_runs.state.control_state import ControlState
from runewright_runs.state.new_run_state import NewRunState
from runewright_runs.state.runs_state import RunsState

# This is a variable of the browser here, which the type checker cannot see.
_PAGE: Final[Any] = RunsState.page

_PAUSE: Final = "M8 6.5H10.6V17.5H8ZM13.4 6.5H16V17.5H13.4Z"
_PLAY: Final = "M9 6.5 18 12 9 17.5Z"


# ── Head ─────────────────────────────────────────────────────────────────


def _if(action: str, button: rx.Component) -> rx.Component:
    return rx.cond(_PAGE.actions.contains(action), button)


def _sign(shape: str) -> rx.Component:
    return rx.el.svg(
        rx.el.path(d=shape),
        view_box="0 0 24 24",
        width="20",
        height="20",
        fill="currentColor",
        custom_attrs={"aria-hidden": True},
    )


def _buttons() -> rx.Component:
    download = ControlState.download(_PAGE.id)
    return rx.fragment(
        _if("download", kit.second_button(text("run.download"), on_click=download)),
        _if(
            "pause",
            kit.second_button(
                text("run.pause"),
                left_section=_sign(_PAUSE),
                on_click=ControlState.pause,
            ),
        ),
        _if(
            "resume",
            kit.second_button(
                text("run.resume"),
                left_section=_sign(_PLAY),
                on_click=ControlState.resume,
            ),
        ),
        _if(
            "limit",
            kit.second_button(
                text("run.limit_set"), on_click=ControlState.ask_for_limit
            ),
        ),
        _if("end", kit.second_button(text("run.end"), on_click=ControlState.end)),
        _if("retry", kit.main_button(text("run.retry"), on_click=ControlState.resume)),
        _if(
            "raise",
            kit.main_button(text("run.raise"), on_click=ControlState.ask_for_limit),
        ),
        _if("new", kit.main_button(text("run.new"), on_click=NewRunState.open_dialog)),
    )


def _head() -> rx.Component:
    return rx.el.header(
        rx.el.div(rx.el.h1(_PAGE.title), rx.el.p(_PAGE.about)),
        _buttons(),
        class_name="rw-run-head",
    )


def _notice() -> rx.Component:
    return rx.cond(
        _PAGE.notice,
        rx.el.section(
            rx.el.strong(_PAGE.notice),
            rx.el.p(_PAGE.hint),
            class_name="rw-run-notice",
            custom_attrs={"role": "status"},
        ),
    )


# ── Live ─────────────────────────────────────────────────────────────────


def _word(word: Any, number: rx.Var[int]) -> rx.Component:
    """A `Word`. The text of a document is never HTML of this page."""
    return rx.cond(
        word["type"],
        rx.el.mark(
            word["text"], rx.el.small(word["type"]), style={"--rw-word": number}
        ),
        rx.el.span(word["text"]),
    )


def _sentence() -> rx.Component:
    return rx.el.p(
        rx.foreach(_PAGE.words, _word),
        # Another passage is another element, so its words are marked one by one.
        key=_PAGE.source + _PAGE.relation,
        lang=_PAGE.language,
        class_name="rw-run-sentence",
    )


def _relation() -> rx.Component:
    return rx.el.div(
        rx.cond(
            _PAGE.relation,
            rx.fragment(rx.el.strong(_PAGE.relation), rx.el.span(_PAGE.relation_state)),
        ),
        class_name="rw-run-relation",
        custom_attrs={
            "data-refused": _PAGE.is_refused,
            "data-empty": _PAGE.relation == "",
        },
    )


def _number(value: Any, label: str) -> rx.Component:
    return rx.el.div(rx.el.strong(value), rx.el.span(label))


def _live() -> rx.Component:
    return rx.el.section(
        rx.el.header(rx.el.h2(_PAGE.head), rx.el.span(_PAGE.source)),
        _sentence(),
        _relation(),
        rx.el.footer(
            _number(_PAGE.things, text("run.things")),
            _number(_PAGE.relations, text("run.relations")),
            _number(_PAGE.spent, text("run.spent")),
        ),
        class_name="rw-card rw-run-live",
    )


# ── Results ──────────────────────────────────────────────────────────────


def _beat() -> rx.Component:
    return rx.el.section(
        rx.el.h2(text("run.beat")),
        rx.el.p(text("run.beat_hint")),
        class_name="rw-card rw-run-card",
    )


def _limit(limit: Any) -> rx.Component:
    """A `LimitRow`."""
    result = rx.match(
        limit.state, ("met", text("run.met")), ("missed", text("run.missed")), ""
    )
    return rx.el.tr(
        rx.el.th(limit.name, scope="row"),
        rx.el.td(rx.el.strong(limit.value)),
        rx.el.td(limit.limit),
        rx.el.td(
            rx.cond(
                limit.state,
                rx.el.span(result, custom_attrs={"data-state": limit.state}),
            )
        ),
    )


def _limits() -> rx.Component:
    version: Any = RunsState.measured_version
    return rx.el.section(
        rx.el.h2(text("run.limits")),
        rx.cond(version, rx.fragment(), rx.el.p(text("run.limits_hint"))),
        rx.el.table(
            rx.el.thead(
                rx.el.tr(
                    rx.el.th(text("run.column.measure"), scope="col"),
                    rx.el.th(version, scope="col"),
                    rx.el.th(text("run.column.limit"), scope="col"),
                    rx.el.th(text("run.column.result"), scope="col"),
                )
            ),
            rx.el.tbody(rx.foreach(RunsState.limits, _limit)),
        ),
        class_name="rw-card rw-run-card rw-run-limits",
    )


def _notes() -> rx.Component:
    """What a person should check in a draft."""
    return rx.cond(
        _PAGE.notes,
        rx.el.section(
            rx.el.h2(text("run.check")),
            rx.el.ul(rx.foreach(_PAGE.notes, rx.el.li)),
            class_name="rw-card rw-run-card",
        ),
    )


# ── All runs ─────────────────────────────────────────────────────────────


def _delete(run: Any) -> rx.Component:
    """The button that deletes a `HistoryRow`."""
    can_edit: Any = RunsState.can_edit
    return rx.cond(
        can_edit & run.is_deletable,
        kit.remove_button(
            run.title,
            on_confirm=ControlState.delete(run.id),
            detail=text("run.delete_hint"),
            size="compact-sm",
        ),
    )


def _earlier_run(run: Any) -> rx.Component:
    """A `HistoryRow`."""
    return mn.table.tr(
        mn.table.td(link(run.title, to=page(f"/p/{RunsState.slug}/runs/{run.id}"))),
        mn.table.td(run.started),
        mn.table.td(run.passages, class_name="rw-number"),
        mn.table.td(run.found),
        mn.table.td(run.cost, class_name="rw-number"),
        mn.table.td(run.state),
        mn.table.td(_delete(run)),
        custom_attrs={"aria-current": rx.cond(run.id == _PAGE.id, "true", "false")},
    )


def _history() -> rx.Component:
    columns = ("run", "started", "passages", "found", "cost", "state")
    return kit.card(
        kit.table(
            mn.table.thead(
                mn.table.tr(
                    *(
                        mn.table.th(
                            text(f"run.column.{name}"),
                            class_name=(
                                "rw-number" if name in {"passages", "cost"} else ""
                            ),
                        )
                        for name in columns
                    ),
                    mn.table.th(),
                )
            ),
            mn.table.tbody(rx.foreach(RunsState.history, _earlier_run)),
        ),
        title=text("run.earlier"),
    )


# ── Page ─────────────────────────────────────────────────────────────────


def _run() -> rx.Component:
    return rx.fragment(
        _head(),
        _notice(),
        steps(),
        rx.el.div(
            _live(),
            rx.el.div(_notes(), _beat(), _limits()),
            class_name="rw-run-body",
        ),
        _history(),
    )


def _nothing_yet() -> rx.Component:
    start = kit.main_button(text("run.new"), on_click=NewRunState.open_dialog)
    return rx.fragment(
        rx.el.h1(text("run.title")),
        steps(),
        kit.card(
            kit.empty_view(
                text("run.none"),
                text("run.none_hint"),
                icon="play",
                action=rx.cond(RunsState.can_edit, start),
            )
        ),
    )


def _missing() -> rx.Component:
    return kit.empty_view(
        text("run.missing"),
        text("run.missing_hint"),
        icon="search_x",
        action=kit.main_button(
            text("run.earlier"), on_click=rx.redirect(page(f"/p/{RunsState.slug}/runs"))
        ),
    )


def runs_page_content() -> rx.Component:
    """The run that is open, or what to do if there is none."""
    return rx.el.div(
        rx.cond(
            RunsState.is_loading,
            kit.loading_lines(6),
            rx.cond(
                RunsState.is_missing,
                _missing(),
                rx.cond(_PAGE, _run(), _nothing_yet()),
            ),
        ),
        class_name="rw-run",
    )
