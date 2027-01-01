"""The dialogs for the members of a project and for its end."""

from typing import Any, Final

import appkit_mantine as mn
import reflex as rx
from runewright_ui import kit
from runewright_ui.language import text

from runewright_projects.backend.models import Role
from runewright_projects.state.members_state import MembersState

_ROLES: Final = [{"value": str(r), "label": text(f"role.{r}")} for r in Role]


def _role_name(role: rx.Var[str]) -> rx.Var[str]:
    return rx.match(role, *((str(r), text(f"role.{r}")) for r in Role), "")


def _member_row(member: Any) -> rx.Component:
    """A `Member` with the role. An owner can change it."""
    return mn.group(
        kit.person(member.name, member.user_id),
        mn.stack(
            mn.text(member.name, fw=600),
            mn.text(member.email, size="sm", c="dimmed"),
            gap="0",
            flex=1,
            miw=0,
        ),
        rx.cond(
            MembersState.is_owner,
            mn.group(
                mn.select(
                    data=_ROLES,
                    value=member.role,
                    on_change=MembersState.set_role(member.user_id),
                    allow_deselect=False,
                    aria_label=text("projects.role_of", person=member.name),
                    size="sm",
                    w=120,
                ),
                kit.remove_button(
                    text("projects.remove_person", person=member.name),
                    on_confirm=MembersState.remove_member(member.user_id),
                    size="sm",
                ),
                wrap="nowrap",
            ),
            mn.badge(_role_name(member.role)),
        ),
        wrap="nowrap",
    )


def _invitation() -> rx.Component:
    return rx.form(
        mn.divider(mb="lg"),
        mn.group(
            mn.text_input(
                name="email",
                type="email",
                label=text("projects.email"),
                error=MembersState.email_error,
                required=True,
                flex=1,
            ),
            mn.select(
                name="role",
                label=text("projects.role"),
                data=_ROLES,
                default_value=str(Role.READER),
                allow_deselect=False,
                w=130,
            ),
            kit.main_button(text("projects.invite"), type="submit", size="lg", mt=28),
            align="flex-start",
        ),
        on_submit=MembersState.invite,
        # A problem and the choice of another project keep what was typed.
        key=MembersState.form_version,
    )


def people_dialog() -> rx.Component:
    return kit.dialog(
        mn.select(
            label=text("projects.project"),
            data=MembersState.choices,
            value=MembersState.chosen,
            on_change=MembersState.choose_project,
            allow_deselect=False,
        ),
        rx.foreach(MembersState.people, _member_row),
        rx.cond(
            MembersState.is_owner,
            rx.fragment(
                _invitation(),
                mn.box(
                    kit.quiet_button(
                        text("projects.delete_named", name=MembersState.chosen_name),
                        icon="trash_2",
                        color="red",
                        mr="auto",
                        on_click=MembersState.ask_to_delete,
                    ),
                    class_name="rw-dialog-buttons",
                ),
            ),
        ),
        title=text("projects.invite_people"),
        opened=MembersState.dialog == "people",
        on_close=MembersState.close,
    )


def delete_dialog() -> rx.Component:
    return kit.dialog(
        rx.form(
            mn.stack(
                mn.text(text("projects.delete_what")),
                mn.text_input(
                    name="name",
                    label=text("projects.type_name"),
                    error=MembersState.name_error,
                    custom_attrs={"data-autofocus": True, "autoComplete": "off"},
                ),
                kit.dialog_buttons(
                    kit.main_button(
                        text("projects.delete"), type="submit", color="red"
                    ),
                    on_cancel=MembersState.close,
                ),
                gap="lg",
            ),
            on_submit=MembersState.delete,
        ),
        title=text("projects.delete_named", name=MembersState.chosen_name),
        opened=MembersState.dialog == "delete",
        on_close=MembersState.close,
    )
