"""Names that can be longer than their place, e.g., of a file."""

import reflex as rx

_SCRIPT = rx.asset("long_name.jsx", shared=True)


class _LongName(rx.Component):
    library = _SCRIPT.importable_path
    tag = "LongName"

    name: rx.Var[str]


def long_name(
    content: rx.Component, name: str | rx.Var[str], class_name: str = ""
) -> rx.Component:
    """Show *name* in a popover while *content* cuts it.

    The part of *content* with the class ``rw-long-name`` has at most two lines. The
    popover opens under the pointer, and when something in *content* gets the focus.
    """
    return _LongName.create(content, name=name, class_name=class_name)
