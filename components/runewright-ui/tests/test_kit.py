"""The components follow the rules in section 8 of the design system."""

import pytest
import reflex as rx
from runewright_ui import kit
from runewright_ui.kit import FactState


class KitState(rx.State):
    """Values that are only known in the browser."""

    count: int = 0
    kind: int = 3
    icon: str = "box"
    state: str = "found"
    person: str = "Lena K."
    names: list[str] = []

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
    label = str(kit.state_label(KitState.state, person=KitState.person, language="de"))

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


def test_at_most_three_people_are_shown() -> None:
    names = ["Lena K.", "Aiko R.", "Tom B.", "Jo F.", "Sam W."]
    group = str(kit.people(names))

    assert group.count("Avatar,") == 3
    assert "Tom B." in group
    assert "and 2 more" in group


def test_no_number_is_shown_for_three_people() -> None:
    assert "more" not in str(kit.people(["Lena K.", "Aiko R.", "Tom B."]))


def test_people_can_come_from_the_state() -> None:
    group = str(kit.people(KitState.names))

    assert "names_rx_state_" in group
    assert "Array.prototype.map.call" in group or ".map(" in group


def test_the_row_under_the_pointer_follows_the_color_mode() -> None:
    assert "var(--rw-row-hover)" in str(kit.table())
