"""Read ontology files."""

from pathlib import Path

import yaml
from pydantic import ValidationError

from runewright.ontology.domain import Ontology


class OntologyError(Exception):
    """An ontology file cannot be read or breaks a rule of the format."""


def load_ontology(path: Path) -> Ontology:
    """Read and check the ontology file at *path*."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return Ontology.model_validate(data)
    except (OSError, UnicodeError) as exc:
        raise OntologyError(f"{path} cannot be read: {exc}") from exc
    except yaml.YAMLError as exc:
        raise OntologyError(f"{path} is not valid YAML: {exc}") from exc
    except ValidationError as exc:
        problems = [
            f"{'.'.join(map(str, error['loc'])) or 'file'}: {error['msg']}"
            for error in exc.errors()
        ]
        raise OntologyError(f"{path}: " + "; ".join(problems)) from exc
