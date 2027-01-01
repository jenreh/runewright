"""The frame around every page, see section 3 of the UI spec."""

from collections.abc import Callable
from typing import Any, Final

import appkit_mantine as mn
import reflex as rx
from appkit_apps import PROFILE_ROUTE, USER_ADMIN_ROUTE
from appkit_apps.navigation import app_switcher
from appkit_user.authentication.components.components import requires_admin
from appkit_user.authentication.states import LoginState, UserSession
from reflex_components_core.react_router import link
from runewright_models import MODELS_PAGE
from runewright_projects import Project, Role
from runewright_runs.components.dock import project_dock
from runewright_runs.state.runs_state import RunsState
from runewright_ui import kit
from runewright_ui.addresses import page
from runewright_ui.design.provider import with_design
from runewright_ui.language import LanguageState, switch_language, text
from runewright_ui.timer import timer

from runewright_app.navigation import Tab
from runewright_app.states.frame_state import FrameState

# These are variables of the browser here, which the type checker cannot see.
_PROJECT: Final[Any] = FrameState.project
_VISITORS: Final[Any] = FrameState.visitors
_USER: Final[Any] = UserSession.user

_REFRESH_SECONDS: Final = 20

LOADS: Final[Any] = [FrameState.refresh, RunsState.refresh]
"""With these events a page of a project reads what the frame shows."""

_ICONS: Final = {
    Tab.DOCUMENTS: "files",
    Tab.WORKBENCH: "waypoints",
    Tab.ONTOLOGY: "shapes",
    Tab.DECISIONS: "circle_help",
    Tab.RUNS: "play",
    Tab.SHARE: "share_2",
}


def _open(tab: Tab) -> rx.event.EventSpec:
    return rx.redirect(page(f"/p/{_PROJECT.slug}/{tab}"))


def _mark(is_current: bool) -> dict[str, Any]:
    return {"aria-current": "page"} if is_current else {}


# ── Header ───────────────────────────────────────────────────────────────


def _logo() -> rx.Component:
    """The icon as part of the page, because its colors follow the mode."""
    return kit.hexagon(
        rx.el.path(d="M16 10.5 21.5 16 16 21.5 10.5 16Z", fill="var(--rw-accent)"),
        size=28,
        line_width=3,
        color="var(--rw-ink)",
    )


def _chevron() -> rx.Component:
    return rx.el.svg(
        rx.el.path(
            d="M3 4.5 6 7.5 9 4.5",
            fill="none",
            stroke="var(--rw-ink-muted)",
            stroke_width="1.6",
        ),
        view_box="0 0 12 12",
        width="12",
        height="12",
        custom_attrs={"aria-hidden": True},
    )


def _switch(tab: Tab) -> rx.Component:
    def item(project: rx.vars.ObjectVar[Project]) -> rx.Component:
        return mn.menu.item(
            project.name, on_click=rx.redirect(page(f"/p/{project.slug}/{tab}"))
        )

    return mn.menu(
        mn.menu.target(
            mn.unstyled_button(
                kit.hexagon(size=20, line_width=3.4),
                rx.el.span(_PROJECT.name),
                _chevron(),
                type="button",
                class_name="rw-switch",
                custom_attrs={"aria-label": text("frame.switch")},
            )
        ),
        mn.menu.dropdown(
            mn.menu.search(
                placeholder=text("frame.search"), on_change=FrameState.search
            ),
            rx.cond(
                FrameState.offered,
                rx.foreach(FrameState.offered, item),
                mn.menu.label(text("frame.no_match")),
            ),
            mn.menu.divider(),
            mn.menu.item(text("projects.all"), on_click=rx.redirect(page("/projects"))),
        ),
        width=280,
        position="bottom-start",
    )


def _tabs(current: Tab) -> rx.Component:
    return rx.el.nav(
        *(
            link(
                text(f"tab.{tab}"),
                to=page(f"/p/{_PROJECT.slug}/{tab}"),
                class_name="rw-tab",
                custom_attrs=_mark(tab == current),
            )
            for tab in Tab
            if tab is not Tab.SHARE
        ),
        class_name="rw-tabs",
        custom_attrs={"aria-label": text("frame.pages")},
    )


def _visitor(visitor: Any) -> rx.Component:
    """A line for a `Visitor`."""
    tab = rx.match(visitor.page, *((str(t), text(f"tab.{t}")) for t in Tab), "")
    return mn.group(
        kit.person(visitor.name, visitor.user_id),
        mn.text(visitor.name, flex=1, fw=600),
        mn.text(tab, size="sm", c="dimmed"),
        wrap="nowrap",
        px="sm",
        py="xs",
    )


def _who_is_here() -> rx.Component:
    return mn.menu(
        mn.menu.target(
            mn.unstyled_button(
                rx.el.span(
                    rx.foreach(
                        _VISITORS[:3], lambda each: kit.person(each.name, each.user_id)
                    ),
                    class_name="rw-people",
                ),
                rx.cond(
                    _VISITORS.length() == 1,
                    text("frame.here.one"),
                    text("frame.here.many", count=_VISITORS.length()),
                ),
                type="button",
                class_name="rw-here",
            )
        ),
        mn.menu.dropdown(
            mn.menu.label(text("frame.here_hint")),
            rx.foreach(_VISITORS, _visitor),
        ),
        width=280,
        position="bottom-end",
    )


def _share(current: Tab) -> rx.Component:
    return kit.second_button(
        text("tab.share"),
        on_click=_open(Tab.SHARE),
        custom_attrs=_mark(current is Tab.SHARE),
    )


def _account() -> rx.Component:
    return mn.menu(
        mn.menu.target(
            mn.unstyled_button(
                kit.person(_USER.name, _USER.user_id, size=34),
                type="button",
                class_name="rw-account",
                custom_attrs={"aria-label": text("frame.account")},
            )
        ),
        mn.menu.dropdown(
            mn.menu.label(_USER.name),
            mn.menu.item(
                text("profile.title"),
                left_section=rx.icon("user", size=16),
                on_click=rx.redirect(PROFILE_ROUTE),
            ),
            requires_admin(
                mn.menu.item(
                    text("frame.users"),
                    left_section=rx.icon("users", size=16),
                    on_click=rx.redirect(USER_ADMIN_ROUTE),
                ),
                mn.menu.item(
                    text("frame.models"),
                    left_section=rx.icon("cpu", size=16),
                    on_click=rx.redirect(page(MODELS_PAGE)),
                ),
            ),
            mn.menu.item(
                text("colormode.toggle"),
                left_section=rx.icon("sun_moon", size=16),
                on_click=rx.toggle_color_mode,
            ),
            mn.menu.item(
                text("language.other"),
                left_section=rx.icon("languages", size=16),
                on_click=switch_language(),
            ),
            mn.menu.divider(),
            mn.menu.item(
                text("frame.sign_out"),
                left_section=rx.icon("log_out", size=16),
                on_click=LoginState.logout,
            ),
        ),
        width=280,
        position="bottom-end",
    )


def _header(*left: rx.Component, right: rx.Component | str = "") -> rx.Component:
    return rx.el.header(
        link(
            _logo(),
            "Runewright",
            to=page("/projects"),
            class_name="rw-home",
            custom_attrs={"aria-label": text("frame.home")},
        ),
        *left,
        mn.box(right, app_switcher(), _account(), class_name="rw-header-right"),
        class_name="rw-header",
    )


def app_frame(
    content: rx.Component | str, right: rx.Component | str = ""
) -> rx.Component:
    """The frame of the pages that belong to no project.

    Args:
        content: The page.
        right: Buttons of the page for the header.
    """
    return with_design(
        mn.box(
            _header(right=right),
            rx.el.main(content, class_name="rw-main"),
            class_name="rw-frame",
            custom_attrs={"lang": LanguageState.language},
        )
    )


# ── Project ──────────────────────────────────────────────────────────────


def _missing_view() -> rx.Component:
    return kit.empty_view(
        text("frame.missing"),
        text("frame.missing_hint"),
        icon="folder_x",
        action=kit.main_button(
            text("projects.all"), on_click=rx.redirect(page("/projects"))
        ),
    )


def unbuilt_view(tab: Tab) -> rx.Component:
    """Stands for a page that a later version adds."""
    return kit.empty_view(
        text("frame.unbuilt"),
        text("frame.unbuilt_hint", page=text(f"tab.{tab}")),
        icon=_ICONS[tab],
    )


def project_frame(tab: Tab) -> Callable[[rx.Component], rx.Component]:
    """Return the frame for one page of a project."""

    def frame(content: rx.Component) -> rx.Component:
        view = mn.box(
            _header(
                rx.cond(_PROJECT, rx.fragment(_switch(tab), _tabs(tab))),
                right=rx.cond(
                    _PROJECT,
                    rx.fragment(
                        rx.cond(_VISITORS, _who_is_here()),
                        rx.cond(_PROJECT.role == Role.OWNER, _share(tab)),
                    ),
                ),
            ),
            rx.el.main(
                mn.box(
                    rx.cond(
                        FrameState.is_missing,
                        _missing_view(),
                        rx.cond(_PROJECT, content, kit.loading_lines(4)),
                    ),
                    class_name="rw-wide",
                ),
                mn.box(
                    kit.empty_view(
                        text("frame.small"), text("frame.small_hint"), icon="monitor"
                    ),
                    class_name="rw-small",
                ),
                class_name="rw-main",
            ),
            rx.cond(_PROJECT, project_dock(is_run_page=tab is Tab.RUNS)),
            timer(seconds=_REFRESH_SECONDS, on_tick=FrameState.refresh),
            class_name="rw-frame",
            custom_attrs={"lang": LanguageState.language},
        )
        return with_design(view)

    return frame
