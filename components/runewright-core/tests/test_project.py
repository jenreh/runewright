import pytest
from runewright.cli import app
from runewright.evidence import load_evidence
from runewright.project import ProjectError, create_project, load_project
from typer.testing import CliRunner

runner = CliRunner()


def _run(*args):
    return runner.invoke(app, [str(a) for a in args])


def test_creates_a_project_with_its_profile(tmp_path) -> None:
    folder = create_project(tmp_path, "pump-station", "local", ["de"])

    project = load_project(folder)
    assert (project.name, project.profile, project.languages) == (
        "pump-station",
        "local",
        ["de"],
    )
    assert (folder / "documents").is_dir()


def test_a_cloud_project_needs_the_agreement_of_the_customer(tmp_path) -> None:
    with pytest.raises(ProjectError, match="agreed"):
        create_project(tmp_path, "p", "cloud", ["en"])

    folder = create_project(tmp_path, "p", "cloud", ["en"], customer_agreed=True)
    assert load_project(folder).customer_agreed


@pytest.mark.parametrize("name", ["../x", "A b", ""])
def test_refuses_a_name_that_is_no_folder_name(tmp_path, name) -> None:
    with pytest.raises(ProjectError, match="name"):
        create_project(tmp_path, name, "local", ["en"])


def test_does_not_overwrite_a_project(tmp_path) -> None:
    create_project(tmp_path, "p", "local", ["en"])

    with pytest.raises(ProjectError, match="already"):
        create_project(tmp_path, "p", "local", ["en"])


def test_there_is_no_project_in_an_empty_folder(tmp_path) -> None:
    assert load_project(tmp_path) is None


def test_a_wrong_project_file_is_an_error(tmp_path) -> None:
    (tmp_path / "runewright.yaml").write_text("name: p\nprofile: moon\n")

    with pytest.raises(ProjectError, match="profile"):
        load_project(tmp_path)


def test_new_and_read(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    created = _run("new", "pumps", "--profile", "local", "--language", "de")
    assert created.exit_code == 0, created.output
    (tmp_path / "pumps" / "documents" / "a.txt").write_text("Pump P-1 runs.")
    monkeypatch.chdir(tmp_path / "pumps")

    result = _run("read", "documents")

    assert result.exit_code == 0, result.output
    assert "a: 1 passages, 0 tables" in result.output
    (record,) = load_evidence(tmp_path / "pumps" / "evidence.jsonl").values()
    assert record.text == "Pump P-1 runs."


def test_read_fails_if_a_file_is_damaged(tmp_path) -> None:
    (tmp_path / "a.pdf").write_bytes(b"x")

    result = _run("read", tmp_path, "--out", tmp_path / "e.jsonl")

    assert result.exit_code == 1
    assert "a.pdf" in result.stderr


def test_read_reports_a_missing_path(tmp_path) -> None:
    result = _run("read", tmp_path / "none")

    assert result.exit_code == 1
    assert "does not exist" in result.stderr


def test_new_reports_an_error(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)

    result = _run("new", "pumps")

    assert result.exit_code == 1
    assert "--customer-agreed" in result.stderr


def test_the_profile_of_a_project_cannot_be_changed_by_an_option(
    test_files, tmp_path, monkeypatch
) -> None:
    create_project(tmp_path, "p", "local", ["en"])
    monkeypatch.chdir(tmp_path / "p")

    result = _run("test", *test_files, "--profile", "cloud")

    assert result.exit_code == 1
    assert "local" in result.stderr
    # Without the option the project decides, so a local address is needed.
    assert "--base-url" in _run("test", *test_files).stderr
