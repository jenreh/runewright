"""Read test sets, and read and write reports."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ValidationError

from runewright.testing.domain import Report, TestSet, TestSetError


def _load[T: BaseModel](path: Path, kind: type[T]) -> T:
    try:
        # A report is JSON, which YAML reads too.
        return kind.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise TestSetError(f"{path} cannot be read: {exc}") from exc
    except ValidationError as exc:
        problems = [
            f"{'.'.join(map(str, e['loc'])) or 'file'}: {e['msg']}"
            for e in exc.errors()
        ]
        raise TestSetError(f"{path}: " + "; ".join(problems)) from exc


def load_testset(path: Path) -> TestSet:
    return _load(path, TestSet)


def load_report(path: Path) -> Report:
    return _load(path, Report)


def save_report(report: Report, path: Path) -> None:
    path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
