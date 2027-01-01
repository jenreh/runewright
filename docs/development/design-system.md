---
sources: [components/runewright-ui, components/runewright-documents, components/runewright-models, components/runewright-runs, runewright_app/pages.py, runewright_app/components]
---

# Build a page with the design system

The package `runewright-ui` contains the colors, sizes, texts and general components of the app. This page shows how to use them. The app must look exactly like the boards on the design canvas. The [design system](https://github.com/jenreh/runewright/blob/main/spec/design-system.md) has their values and rules.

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

Use a function from `kit` if there is one. Use `appkit_mantine` directly for everything else, e.g., for fields and menus. The theme gives them the right look, so do not change their sizes.

| Function in `kit` | Use it for |
|---|---|
| `main_button` | The main action of a view. A view has at most one. |
| `second_button`, `quiet_button` | Other actions |
| `icon_button` | A button that shows only an icon. Its label is shown as a hint. |
| `remove_button` | Removing something. It asks before it does this. |
| `card`, `table` | White areas and tables |
| `empty_view`, `loading_lines` | A view without content, or while the content is loading |
| `loading_page` | Gray lines in the shape of a page, for a document that is loading |
| `kind_label` | The type of a thing, with its icon and color |
| `state_label` | Where a fact comes from, e.g., "Checked by Lena K." |
| `counter` | The number of things that wait for a person. It is hidden at 0. |
| `person`, `people` | The initials of one person, or of at most three people |
| `long_name` | A name that can be long, such as the name of a file. It has at most two lines, and a popover shows all of it. |
| `choices` | Cards for 2 to 4 options that need an explanation. `locked` names the ones that nobody can choose now. |
| `hexagon` | The six steps of a project |
| `run_dock`, `idle_dock` | The process dock with a run and without one. A page does not need them, because the frame adds the dock. |

A disabled button needs a `hint` that says what is missing. Without it, the function raises a `ValueError`.

## Put a page into the frame

`app_frame` adds the header to a page that belongs to no project. Its argument `right`
puts buttons of the page into the header. `project_frame` also
adds the tabs, the people who are here and the process dock:

```python
create_documents_page(
    project_frame(Tab.DOCUMENTS), on_load=LOADS, max_bytes=max_bytes
)
```

`create_documents_page` is in `pages.py` of the package. It calls `authenticated_page` with
the frame as its `template`, so the package does not need to know the app. `LOADS` is in
`runewright_app/components/frame.py`. It has the events that fill the header and the process dock.

The frame shows the content only if the person is a member of the project. This hides it,
but it does not protect the data. Each event of the page must also read its data through
a service that checks the role. `test_guards.py` fails if an event does
not check the session.

Do not give a text field a `value` from the state. The field would then wait for the
server after each letter and lose letters when somebody types fast. Use `default_value`
or a form.

## Choose an icon for a type

Each project has its own types. `icon_for` finds an icon from the name of a type in English or German:

```python
from runewright_ui.design.icons import icon_for

icon_for("Safety standard")  # "badge_check"
icon_for("Unknown word")  # "shapes"
```

## Add a text

All texts are in `texts/en.json` and `texts/de.json`. Add each new text to both files. A
test fails if one is missing.

Two functions with the name `text` return them. Which one you need depends on where the
text is used:

| Import | Use it in | Result |
|---|---|---|
| `from runewright_ui.language import text` | Components and pages | A Reflex variable with both languages. The browser shows the chosen one. |
| `from runewright_ui.texts import text` | States and `backend/` | A string in the language of the person whose event runs |

```python
text("action.cancel")  # in the chosen language
text("action.cancel", "de")  # always in German
text("remove.question", what="GB-7")
```

A component cannot test the result with `if`, because only the browser knows the
language. Use `rx.cond` instead.

## Switch the language

A person switches between English and German in the account menu or on the login page. The
browser stores the choice as `rw-language`, and the app starts in English without it. The
page then loads again, because the states also hold sentences that the server wrote.
`SpeakLanguage` is a middleware of Reflex. It tells the server the language before each event.

A sentence that the server writes must be written again when the page loads. If nothing
does this, keep only a key in the state and let the component choose the text, as
`NewProjectState.progress` does.

The texts of appkit are not in our language files and stay in German, e.g., the user
management, the details on the profile page and the errors of the login.

## Change a color or a size

The [README of the package](https://github.com/jenreh/runewright/blob/main/components/runewright-ui/README.md) has the steps. All values are in `design/tokens.py`.

There is one place for each kind of styling:

| What | Where |
|---|---|
| Colors, font sizes and other shared values | `design/tokens.py`. `uv run python -m runewright_ui.design.tokens` writes them into `design/tokens.css` as the CSS variables `--rw-*`. A test fails if you forget this. |
| Defaults of Mantine components | `design/theme.py` |
| Rules that the theme cannot set | `design/runewright.css`. A host shows several apps, so each rule needs a class that starts with `rw-`, or `:root:where(:has(.app-runewright))` in front. |
| Layout of one page | Component props on that page, or its own section in `runewright.css` |

## What the tests check

`task test` fails in these cases:

- A file outside `design/` contains a color value or a font size.
- A color or a text size of `design/tokens.py` is not the one of the boards.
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

`runewright_app/components/login.py` uses a golden-ratio split: the left brand panel takes about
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
sizes of the layout are props in `runewright_app/components/login.py`, and the texts are in the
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
