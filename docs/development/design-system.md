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

There is one place for each kind of styling:

| What | Where |
|---|---|
| Colors, font sizes and other shared values | `design/tokens.py`. `DesignPlugin` turns them into the CSS variables `--rw-*` at each build. |
| Defaults of Mantine components | `design/theme.py` |
| Rules that the theme cannot set | `assets/css/runewright.css` |
| Layout of one page | Component props on that page |

## What the tests check

`task test` fails in these cases:

- A file outside `design/` contains a color value or a font size.
- A text does not have enough contrast to its background, in light or dark mode.
- The app uses a CSS variable that `design/tokens.py` does not define.
- A page loads a font, a script or a style sheet from another server.
- A text is missing in one of the two languages.

## Light and dark mode

Use the CSS variables `--rw-*` for every color, then a page works in both modes
without further code. A color that must stay the same in both modes comes from
the Mantine palette, e.g., `var(--mantine-color-rune-7)`. Look at each new page in
both modes. The [design system](https://github.com/jenreh/runewright/blob/main/spec/design-system.md)
lists the dark values.

## Login page

`app/pages/login.py` uses a golden-ratio split: the left brand panel takes about
38.2% of the width, and the form takes 61.8%. The brand panel has a deep
green background, a white logo and a quiet ring pattern that fades away from the
corners. Mantine's `Affix` keeps the logo fixed 5rem from the top and left edges.
The form stays vertically centered when there is enough room. On short desktop
windows, its heading stops at the logo lettering's vertical center, which the
page computes from the logo's position and size.
The brand panel currently shows only the logo and pattern.

Mantine's `Flex` switches from stacked panels to the desktop split at the theme's
`md` breakpoint. In one column, the brand panel is a header of 180 px. `Center`, `Stack` and `Group` handle alignment, spacing and the
provider row. The heading and fields use the existing Mantine theme. Custom login
CSS only draws the decorative pattern; no shared grid or logo offsets are needed.

The form uses the fonts, colors and green main button of the design system. The
sizes of the layout are props in `app/pages/login.py`, and the texts are in the
English and German language files.

The form submits to AppKit's `LoginState`. Password reset and the configured OAuth
providers use the same routes and handlers as the standard login page. An OAuth
button calls `LoginState.login_with_provider`, which sends the browser to the
provider. The provider sends it back to `/oauth/<provider>/callback`.

The provider buttons are standard Mantine buttons containing a stack with an icon
above its label. They keep fixed widths and the smaller card radius. Each row is
centered, including rows with only one or two providers.
The Passkey tile with a fingerprint icon signs in with a passkey wherever
[passkeys are on](../operations/users.md#passkeys). The email field also suggests
saved passkeys. An OAuth button is only shown when its provider is set up in
[`oauth_providers`](../operations/configuration.md#settings-that-you-may-want-to-change),
in development mode too. Without passkeys and providers, the whole row is hidden.
