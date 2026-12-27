"""Create and read the project file."""

from pathlib import Path

import yaml
from pydantic import ValidationError

from runewright.models import Profile
from runewright.project.domain import Project, ProjectError

FILE = "runewright.yaml"


def _build(data: object, what: str) -> Project:
    try:
        return Project.model_validate(data)
    except ValidationError as exc:
        problems = [
            f"{'.'.join(map(str, e['loc'])) or 'file'}: {e['msg']}"
            for e in exc.errors()
        ]
        raise ProjectError(f"{what}: " + "; ".join(problems)) from exc


def create_project(
    parent: Path,
    name: str,
    profile: Profile,
    languages: list[str],
    *,
    customer_agreed: bool = False,
) -> Path:
    """Create the folder of a new project and return it."""
    if profile == "cloud" and not customer_agreed:
        raise ProjectError(
            "a hosted model receives the text of the documents: confirm with "
            "--customer-agreed that the customer agreed to this"
        )
    project = _build(
        {
            "name": name,
            "profile": profile,
            "languages": languages,
            "customer_agreed": customer_agreed,
        },
        "new project",
    )
    folder = parent / project.name
    if (folder / FILE).exists():
        raise ProjectError(f"{folder} holds a project already")
    (folder / "documents").mkdir(parents=True, exist_ok=True)
    content = yaml.safe_dump(project.model_dump(), sort_keys=False)
    (folder / FILE).write_text(content, encoding="utf-8")
    return folder


def load_project(folder: Path) -> Project | None:
    """Return the project of *folder*, or ``None`` if it holds none."""
    path = folder / FILE
    if not path.exists():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ProjectError(f"{path} cannot be read: {exc}") from exc
    return _build(data, str(path))
