"""The names of models as text."""

import re


def model_label(name: str) -> str:
    """Return the short name of a model, without its service and its address."""
    model = re.sub(r"^[a-z-]+:(?=[a-z])", "", name.partition("@")[0])
    if match := re.fullmatch(r"claude-([a-z]+)-([\d-]+)", model):
        return f"{match[1].capitalize()} {match[2].replace('-', '.')}"
    return model
