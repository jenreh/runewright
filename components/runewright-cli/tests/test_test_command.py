import json
from collections.abc import Callable

import pytest
import runewright_cli.main
from runewright_cli.main import app
from typer.testing import CliRunner, Result

runner = CliRunner()


@pytest.fixture
def run(monkeypatch, fake, test_files, tmp_path) -> Callable[..., Result]:
    monkeypatch.setattr(
        runewright_cli.main, "build_model", lambda *_args: (fake.model, "fake")
    )

    def _run(*extra):
        args = ["test", *test_files, "--cache", tmp_path / "cache", *extra]
        return runner.invoke(app, [str(a) for a in args])

    return _run


def test_prints_the_measures_and_writes_the_report(run, tmp_path) -> None:
    result = run("--report", tmp_path / "report.json")

    assert result.exit_code == 0, result.output
    assert "same name, same type" in result.output
    assert "not met" not in result.output
    assert json.loads((tmp_path / "report.json").read_text())["model"] == "fake"


def test_fails_if_a_limit_is_missed(run, fake) -> None:
    fake.answers["P-1"]["relations"] = []
    fake.answers["P-1"]["entities"] += [
        {"name": name, "type": "Other", "attributes": [], "quote": "Pump"}
        for name in ("stands", "room")
    ]

    result = run()

    assert result.exit_code == 1
    assert "not met" in result.output
    assert "Suggestions:" in result.output


def test_compares_with_an_earlier_report(run, fake, tmp_path) -> None:
    run("--report", tmp_path / "report.json")
    fake.answers["P-1"]["relations"] = []

    result = run("--baseline", tmp_path / "report.json", "--cache", tmp_path / "other")

    assert "recall_relations fell" in result.output


def test_reports_a_wrong_input(test_files, tmp_path) -> None:
    ontology, _, testset = test_files

    result = runner.invoke(
        app, ["test", str(ontology), str(tmp_path / "none"), str(testset)]
    )

    assert result.exit_code == 1
    assert "cannot be read" in result.stderr


def test_reports_a_local_profile_without_address(test_files) -> None:
    result = runner.invoke(app, ["test", *map(str, test_files), "--profile", "local"])

    assert result.exit_code == 1
    assert "--base-url" in result.stderr
