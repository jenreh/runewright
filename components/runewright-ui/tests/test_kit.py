"""The components follow the rules in section 8 of the design system."""

import re
from typing import cast

import pytest
import reflex as rx
from runewright.base import DomainModel
from runewright_ui import kit
from runewright_ui.kit import FactState
from runewright_ui.kit.people import Size
from runewright_ui.texts import text


class Visitor(DomainModel):
    user_id: int
    name: str


class KitState(rx.State):
    """Values that are only known in the browser."""

    count: int = 0
    kind: int = 3
    icon: str = "box"
    state: str = "found"
    person: str = "Lena K."
    visitors: list[Visitor] = []

    @rx.event
    def remove(self) -> None:
        """Remove something."""


def test_the_three_buttons_differ_in_their_variant() -> None:
    assert 'variant:"filled"' in str(kit.main_button("Add the relation"))
    assert 'variant:"default"' in str(kit.second_button("Compare"))
    assert 'variant:"subtle"' in str(kit.quiet_button("Decide later"))


def test_a_button_can_have_an_icon() -> None:
    assert "LucideUpload" in str(kit.main_button("Upload", icon="upload"))


def test_a_button_says_why_it_is_disabled() -> None:
    button = str(kit.main_button("Add", disabled=True, hint="Choose a relation first."))

    assert "Choose a relation first." in button
    assert '"data-disabled":true' in button
    assert "disabled:true" not in button.replace('"data-disabled":true', "")


def test_a_disabled_button_has_no_action() -> None:
    """Both variants are in the page, but only the active one reacts to a click."""
    button = str(
        kit.main_button(
            "Add",
            disabled=KitState.count == 0,
            hint="Choose a relation first.",
            on_click=KitState.remove,
        )
    )

    assert button.count("onClick:") == 1


def test_a_disabled_button_does_not_send_a_form() -> None:
    """Both variants are in the page, but only the active one sends the form."""
    button = str(
        kit.main_button(
            "Add", disabled=True, hint="Choose a relation first.", type="submit"
        )
    )

    assert button.count('type:"submit"') == 1


def test_a_disabled_button_needs_a_hint() -> None:
    with pytest.raises(ValueError, match="needs a hint"):
        kit.main_button("Add", disabled=True)


def test_an_icon_button_has_a_name_for_screen_readers() -> None:
    button = str(kit.icon_button("undo_2", "Undo"))

    assert '"aria-label":"Undo"' in button
    assert 'label:"Undo"' in button


def test_a_button_that_removes_asks_first() -> None:
    button = str(kit.remove_button("Diskrepanzfehler", on_confirm=KitState.remove))

    assert "Remove Diskrepanzfehler?" in button
    assert "Cancel" in button


def test_the_question_before_removing_exists_in_german() -> None:
    button = str(
        kit.remove_button("Diskrepanzfehler", on_confirm=KitState.remove, language="de")
    )

    assert "Diskrepanzfehler entfernen?" in button
    assert "Abbrechen" in button


@pytest.mark.parametrize("kind", [0, 9])
def test_there_are_only_eight_kinds(kind: int) -> None:
    with pytest.raises(ValueError, match="1 to 8"):
        kit.kind_label("Device", kind=kind, icon="box")


def test_a_kind_shows_its_icon_name_and_color() -> None:
    label = str(kit.kind_label("Fault", kind=5, icon="zap"))

    assert "LucideZap" in label
    assert "Fault" in label
    assert "var(--rw-kind-5)" in label
    assert "var(--rw-kind-5-fill)" in label


def test_a_kind_can_come_from_the_state() -> None:
    label = str(kit.kind_label(KitState.person, kind=KitState.kind, icon=KitState.icon))

    assert "kind_rx_state_" in label
    assert "icon_rx_state_" in label


@pytest.mark.parametrize(
    ("state", "words"),
    [
        (FactState.FOUND, "Found by the model"),
        (FactState.CHECKED, "Checked by Lena K."),
        (FactState.ADDED, "Added by Lena K."),
        (FactState.JOINED, "Joined by Lena K."),
        (FactState.DRAFT, "Draft"),
    ],
)
def test_a_state_label_says_who_did_it(state: FactState, words: str) -> None:
    label = str(kit.state_label(state, person="Lena K."))

    assert words in label
    assert f'"data-state":"{state}"' in label


def test_a_state_label_can_come_from_the_state() -> None:
    state = cast("rx.Var[str]", KitState.state)  # a var on class access
    label = str(kit.state_label(state, person=KitState.person, language="de"))

    assert "Vom Modell gefunden" in label
    assert "Entwurf" in label
    assert "person_rx_state_" in label


def test_a_counter_is_hidden_at_zero() -> None:
    assert "rw-counter" in str(kit.counter(3))
    assert "rw-counter" not in str(kit.counter(0))
    assert "count_rx_state_" in str(kit.counter(KitState.count))


def test_a_card_can_have_a_title() -> None:
    assert "rw-card" in str(kit.card("Content"))
    assert "Your team" in str(kit.card("Content", title="Your team"))


def test_a_card_keeps_the_class_of_the_caller() -> None:
    assert "rw-card wide" in str(kit.card("Content", class_name="wide"))


def test_the_header_of_a_table_stays_visible() -> None:
    table = str(kit.table())

    assert "stickyHeader:true" in table
    assert "tabularNums:true" in table
    assert 'horizontalSpacing:"md"' in table


def test_a_table_can_change_a_default() -> None:
    assert "stickyHeader:false" in str(kit.table(sticky_header=False))


def test_an_empty_view_has_a_reason_and_an_action() -> None:
    view = str(
        kit.empty_view(
            "No documents yet",
            "Upload the first document.",
            icon="file_text",
            action=kit.main_button("Upload"),
        )
    )

    assert "No documents yet" in view
    assert "Upload the first document." in view
    assert 'variant:"filled"' in view


def test_loading_lines_are_hidden_from_screen_readers() -> None:
    lines = str(kit.loading_lines(3))

    assert lines.count("Skeleton,") == 3
    assert "rw-loading" in lines
    assert '"aria-hidden":true' in lines


def test_a_loading_page_has_a_heading_and_paragraphs() -> None:
    page = str(kit.loading_page())

    assert page.count("Skeleton,") == 13
    assert "rw-loading" in page
    assert '"aria-hidden":true' in page


def _people(*names: str) -> list[Visitor]:
    return [Visitor(user_id=number, name=name) for number, name in enumerate(names, 1)]


def test_at_most_three_people_are_shown() -> None:
    group = str(kit.people(_people("Lena K.", "Aiko R.", "Tom B.", "Jo F.", "Sam W.")))

    assert group.count("Avatar,") == 3
    assert "Tom B." in group
    assert "and 2 more" in group


def test_no_number_is_shown_for_three_people() -> None:
    assert "more" not in str(kit.people(_people("Lena K.", "Aiko R.", "Tom B.")))


def test_people_can_come_from_the_state() -> None:
    group = str(kit.people(KitState.visitors))

    assert "visitors_rx_state_" in group
    assert "Array.prototype.map.call" in group or ".map(" in group


@pytest.mark.parametrize(("user_id", "color"), [(1, 1), (6, 6), (7, 1), (13, 1)])
def test_a_person_always_has_the_same_color(user_id: int, color: int) -> None:
    circle = str(kit.person("Lena K.", user_id))

    assert f"var(--rw-person-{color})" in circle
    assert '"aria-label":"Lena K."' in circle


@pytest.mark.parametrize("size", [24, 28, 30, 34])
def test_a_person_has_one_of_four_sizes(size: Size) -> None:
    circle = str(kit.person("Lena K.", 1, size=size))

    assert f"rw-person-{size}" in circle
    assert f"size:{size}" in circle


def test_a_hexagon_has_six_sides_and_can_hold_something() -> None:
    drawing = str(kit.hexagon(rx.el.circle(r=2), size=34, line_width=2.8))

    assert drawing.count("M") == 6
    assert re.search(r"strokeWidth\W+2\.8", drawing)
    assert '"circle"' in drawing
    assert '"aria-hidden":true' in drawing


def test_choices_are_cards_with_a_title_and_a_text() -> None:
    cards = str(
        kit.choices(
            ("read", "Read the documents", "Fill the graph"),
            ("test", "Test with questions", "Compare the answers"),
            label="What to do",
            default_value="read",
        )
    )

    assert cards.count("Radio.Card") == 2
    assert '"What to do"' in cards
    for part in ('value:"test"', '"Test with questions"', '"Compare the answers"'):
        assert part in cards


def test_a_choice_can_be_locked_with_its_reason_in_the_text() -> None:
    cards = str(
        kit.choices(
            ("read", "Read the documents", "Fill the graph"),
            ("test", "Test with questions", "This needs the graph"),
            label="What to do",
            default_value="read",
            locked={"test"},
        )
    )

    assert re.findall(r'"?disabled"?:(true|false)', cards) == ["false", "true"]


def test_a_dock_without_a_run_only_has_a_line_and_a_button() -> None:
    dock = str(kit.idle_dock("the button", line="Version 0.2.0 keeps all limits"))

    for part in ("the button", "Version 0.2.0 keeps all limits", text("dock.idle")):
        assert part in dock
    assert re.search(rf'"aria-label":[^,]+"{text("dock.title")}"', dock)


def test_the_dock_says_what_runs_and_how_far_it_is() -> None:
    steps = [
        {"title": "Read", "percent": 100, "is_current": False},
        {"title": "Test", "percent": 60, "is_current": True},
    ]
    dock = str(
        kit.run_dock(
            "the button",
            state="stopped",
            title="Stopped at your limit",
            line="Saved up to passage 6",
            steps=steps,
            count="6 of 10 passages",
            cost="$0.20",
        )
    )

    assert '"data-state":"stopped"' in dock
    for part in ("the button", "Saved up to passage 6", "6 of 10 passages", "$0.20"):
        assert part in dock
    # The side of the ring, the bar and the name all show which step is meant.
    assert dock.count('?.["is_current"]') == 2
    assert 'role:"status"' in dock, "a screen reader says what changed"


def test_a_dialog_can_be_closed_with_a_named_button() -> None:
    dialog = str(
        kit.dialog(
            "the content",
            kit.dialog_buttons(
                kit.main_button("Rename", type="submit"), on_cancel=KitState.remove
            ),
            title="Rename the pump",
            opened=KitState.count > 0,
            on_close=KitState.remove,
        )
    )

    for part in ("the content", '"Rename the pump"'):
        assert part in dialog
    assert re.search(r'"aria-label"\] : [^,]+"Close"', dialog)
    assert dialog.index('"Cancel"') < dialog.index('"Rename"')
    assert '"rw-dialog-buttons"' in dialog


def test_the_row_under_the_pointer_follows_the_color_mode() -> None:
    assert "var(--rw-row-hover)" in str(kit.table())


def test_a_long_name_is_cut_and_shown_in_full_in_a_popover() -> None:
    name = str(kit.long_name(rx.el.strong("a_long_name.pdf"), "a_long_name.pdf"))

    assert "jsx(LongName," in name
    assert 'name:"a_long_name.pdf"' in name
    assert 'jsx("strong"' in name
