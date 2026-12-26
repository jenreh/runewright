---
sources: [components/runewright-ui, assets/css, app/pages/design.py]
---

# Build a page with the design system

The package `runewright-ui` contains the colors, sizes, texts and general components of the app. This page shows how to use them. The [design system](https://github.com/jenreh/runewright/blob/main/spec/design-system.md) says how the app must look and gives the reasons.

Start the app with `task run`, sign in and open `/design`. The page shows all components. It does not exist in production.

## Write a page

This function returns a card with a table and one button:

```python
import appkit_mantine as mn
import reflex as rx
from runewright_ui import kit


def documents_card() -> rx.Component:
    return kit.card(
        kit.table(
            mn.table.thead(
                mn.table.tr(
                    mn.table.th("Document"),
                    mn.table.th("Pages", class_name="rw-number"),
                )
            ),
            mn.table.tbody(
                mn.table.tr(
                    mn.table.td("Pump manual"),
                    mn.table.td(48, class_name="rw-number"),
                )
            ),
        ),
        mn.group(kit.main_button("Upload documents", icon="upload")),
        title="Documents",
    )
```

Use a function from `kit` if there is one. Use `appkit_mantine` directly for everything else, e.g., for fields and dialogs. The theme gives them the right look.

| Function in `kit` | Use it for |
|---|---|
| `main_button` | The main action of a view. A view has at most one. |
| `second_button`, `quiet_button` | Other actions |
| `icon_button` | A button that shows only an icon. Its label is shown as a hint. |
| `remove_button` | Removing something. It asks before it does this. |
| `card`, `table` | White areas and tables |
| `empty_view`, `loading_lines` | A view without content, or while the content is loading |
| `kind_label` | The type of a thing, with its icon and color |
| `state_label` | Where a fact comes from, e.g., "Checked by Lena K." |
| `counter` | The number of things that wait for a person. It is hidden at 0. |
| `people` | The initials of at most three people |

A disabled button needs a `hint` that says what is missing. Without it, the function raises a `ValueError`.

## Choose an icon for a type

Each project has its own types. `icon_for` finds an icon from the name of a type in English or German:

```python
from runewright_ui.design.icons import icon_for

icon_for("Safety standard")  # "badge_check"
icon_for("Unknown word")  # "shapes"
```

## Add a text

Texts of the components are in `texts/en.json` and `texts/de.json`, and `text` returns them:

```python
from runewright_ui.texts import text

text("action.cancel", "de")  # "Abbrechen"
text("remove.question", what="GB-7")  # "Remove GB-7?"
```

Add each new text to both files. A test fails if one is missing.

## Change a color or a size

The [README of the package](https://github.com/jenreh/runewright/blob/main/components/runewright-ui/README.md) has the steps. All values are in `design/tokens.py`.

## What the tests check

`task test` fails in these cases:

- A file outside `design/` contains a color value or a font size.
- A text does not have enough contrast to its background.
- The style sheet `runewright-tokens.css` does not match `design/tokens.py`.
- A page loads a font, a script or a style sheet from another server.
- A text is missing in one of the two languages.

## Light mode only

The app has no dark mode yet. It sets the light mode each time a page loads, because another app on the same address can have saved the dark mode in the browser.
