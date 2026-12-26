"""Styles for the app. The colors and sizes are in ``runewright_ui.design``."""

import reflex as rx

base_stylesheets = [
    "css/react-zoom.css",
    "css/appkit.css",
    "css/runewright-tokens.css",
    "css/runewright.css",
]

base_style = {
    "font_family": "var(--rw-font-text)",
    rx.icon: {
        "stroke_width": "2px",
    },
}
