"""The parts of the page that are written in JavaScript.

All files are registered in this module, because ``rx.asset`` gives each module its
own folder and the files import each other.
"""

from typing import Any, Final

import reflex as rx
from reflex.components.component import NoSSRComponent

PACKAGES: Final = [
    "@embedpdf/engines@2.15.0",
    "@embedpdf/models@2.15.0",
    "@embedpdf/pdfium@2.15.0",
    "@extend-ai/react-docx@0.9.1",
    "@extend-ai/react-pptx@0.2.0",
    "@extend-ai/react-xlsx@0.16.3",
]
"""The viewers. They load nothing from other servers."""

_MAP: Final = rx.asset("page_map.jsx", shared=True)
_STRIP: Final = rx.asset("page_strip.jsx", shared=True)
_PREVIEW: Final = rx.asset("preview.jsx", shared=True)
for _part in (
    "preview_file.js",
    "preview_pages.js",
    "preview_excel.jsx",
    "preview_pdf.jsx",
    "preview_powerpoint.jsx",
    "preview_simple.jsx",
    "preview_waiting.jsx",
    "preview_word.jsx",
):
    # ``preview.jsx`` imports them, so they only have to be there.
    rx.asset(_part, shared=True)


def _page_number(number: rx.Var[int]) -> tuple[rx.Var[int]]:
    return (number,)


class _PageMap(rx.Component):
    library = _MAP.importable_path
    tag = "PageMap"

    pages: rx.Var[int]
    bars: rx.Var[list[int]]
    places: rx.Var[float]
    width: rx.Var[str]
    page: rx.Var[int]
    label: rx.Var[str]

    on_open: rx.EventHandler[_page_number]  # ty: ignore[invalid-type-form]


class _PageStrip(rx.Component):
    library = _STRIP.importable_path
    tag = "PageStrip"

    kinds: rx.Var[list[str]]
    document: rx.Var[int]
    page: rx.Var[int]
    label: rx.Var[str]
    page_label: rx.Var[str]

    on_open: rx.EventHandler[_page_number]  # ty: ignore[invalid-type-form]


class _Preview(NoSSRComponent):
    """It only works in a browser, so the server does not try to draw it."""

    library = _PREVIEW.importable_path
    tag = "Preview"
    is_default = True
    lib_dependencies: list[str] = PACKAGES

    address: rx.Var[str]
    type: rx.Var[str]
    name: rx.Var[str]
    page: rx.Var[int]
    turns: rx.Var[int]
    zoom: rx.Var[int]
    is_dark: rx.Var[bool]
    lines: rx.Var[Any]
    opening: rx.Var[str]
    failed: rx.Var[str]

    on_scroll_to: rx.EventHandler[_page_number]  # ty: ignore[invalid-type-form]


def page_map(**props: Any) -> rx.Component:
    """Bars that show where more was found. A click sends the number of the page."""
    return _PageMap.create(**props)


def page_strip(**props: Any) -> rx.Component:
    """All pages as small pictures. A click sends the number of the page."""
    return _PageStrip.create(**props)


def file_preview(**props: Any) -> rx.Component:
    """The file as it looks, in the viewer for its type."""
    return _Preview.create(**props)
