# runewright-ui

The interface of Runewright. The [design system](../../spec/design-system.md) defines how it looks, and the [UI spec](../../spec/ui-spec.md) says which pages exist.

| Folder | Content |
|---|---|
| `design/` | Colors, sizes, fonts, theme, icons and the page that shows all components |
| `kit/` | General components for all pages |
| `texts/` | All texts in English and German |

## How to change a color or a size

1. Change the value in `src/runewright_ui/design/tokens.py`. No other file may contain a color value.
2. Write the style sheet again:

   ```bash
   uv run --all-packages python -m runewright_ui.design.stylesheet
   ```

3. Run `task test`. The tests check the contrast of all colors.
4. Start the app with `task run`, sign in and look at `/design`. This page only exists in development.

## How to add a text

Add the text with the same key to `texts/en.json` and `texts/de.json`. A test fails if one of them is missing.
