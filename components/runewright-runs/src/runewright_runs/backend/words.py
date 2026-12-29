"""Numbers, amounts and names as text."""

import re

from runewright_ui.texts import text


def counted(key: str, count: int) -> str:
    """Return a number with its noun."""
    return text(f"{key}.{'one' if count == 1 else 'many'}", count=f"{count:,}")


def dollars(amount: float) -> str:
    """Return an amount of money."""
    return f"${amount:,.2f}"


def model_label(name: str) -> str:
    """Return the short name of a model, without its service and its address."""
    model = re.sub(r"^[a-z-]+:(?=[a-z])", "", name.partition("@")[0])
    if match := re.fullmatch(r"claude-([a-z]+)-([\d-]+)", model):
        return f"{match[1].capitalize()} {match[2].replace('-', '.')}"
    return model
