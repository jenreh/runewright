# runewright-ui

The interface of Runewright. It must look like the boards on the design canvas. The [design system](../../spec/design-system.md) has their values and rules, and the [UI spec](../../spec/ui-spec.md) says which pages exist.

| Folder | Content |
|---|---|
| `design/` | Colors, sizes, fonts, theme, icons and the page that shows all components |
| `kit/` | General components for all pages |
| `texts/` | All texts in English and German |

Each feature has its own package, e.g., [runewright-projects](https://github.com/jenreh/runewright/blob/main/components/runewright-projects) and [runewright-documents](https://github.com/jenreh/runewright/blob/main/components/runewright-documents). The header, the tabs and the process dock are in `runewright_app/components/frame.py`.

## How to change a color or a size

1. Change the value in `src/runewright_ui/design/tokens.py`. No other file may contain a color value.
2. Run `uv run python -m runewright_ui.design.tokens`. It writes `design/tokens.css`, which the pages load.
3. Run `task test`. The tests compare colors and text sizes with the boards and check the contrast. If the boards have changed, change the expected values in `tests/test_design_tokens.py` too.
4. Start the app with `task run`, sign in and look at `/design`. This page only exists in development.

## How to add a text

Add the text with the same key to `texts/en.json` and `texts/de.json`. A test fails if one of them is missing.
