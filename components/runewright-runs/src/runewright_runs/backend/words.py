"""Numbers, amounts and names as text."""

from runewright_ui.texts import text


def counted(key: str, count: int) -> str:
    """Return a number with its noun."""
    return text(f"{key}.{'one' if count == 1 else 'many'}", count=f"{count:,}")


def dollars(amount: float) -> str:
    """Return an amount of money."""
    return f"${amount:,.2f}"
