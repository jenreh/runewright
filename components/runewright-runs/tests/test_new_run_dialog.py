"""The look of the dialog "New analysis"."""

from runewright_runs.components.dialogs import new_run_dialog

DIALOG = str(new_run_dialog())


def test_the_last_row_is_the_one_of_every_dialog() -> None:
    assert '"rw-dialog-buttons"' in DIALOG


def test_a_person_chooses_the_model_in_a_list() -> None:
    assert "jsx(Select,{" in DIALOG
    assert "choose_model" in DIALOG
    assert "allowDeselect:false" in DIALOG, "a run always has a model"


def test_without_a_model_an_administrator_finds_the_way() -> None:
    before, link, _ = DIALOG.partition('"/admin/models"')

    assert "No model is set up for this project yet." in before
    assert link
    assert "is_admin" in before, "for everybody else the page is closed"
