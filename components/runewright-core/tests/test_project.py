import pytest
from runewright.project import ProjectError, create_project, load_project


def test_creates_a_project_with_its_profile(tmp_path) -> None:
    folder = create_project(tmp_path, "pump-station", "local", ["de"])

    project = load_project(folder)
    assert project is not None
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
    agreed = load_project(folder)
    assert agreed is not None
    assert agreed.customer_agreed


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
