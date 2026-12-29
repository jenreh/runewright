"""An event that repeats while a page is open."""

from typing import Any

import reflex as rx

_SCRIPT = rx.asset("timer.js", shared=True)


class _Timer(rx.Component):
    library = _SCRIPT.importable_path
    tag = "Timer"

    seconds: rx.Var[int]
    on_tick: rx.EventHandler[rx.event.no_args_event_spec]  # ty: ignore[invalid-type-form]


def timer(*, seconds: int | rx.Var[int], on_tick: Any) -> rx.Component:
    """Send *on_tick* every few *seconds*. The browser keeps the time.

    So nothing runs on the server for a page that is closed.
    """
    return _Timer.create(seconds=seconds, on_tick=on_tick)
