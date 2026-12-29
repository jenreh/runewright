"""The look of the dialog "New analysis"."""

from runewright_runs.components.dialogs import new_run_dialog


def test_the_last_row_is_the_one_of_every_dialog() -> None:
    assert '"rw-dialog-buttons"' in str(new_run_dialog())
