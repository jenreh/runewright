# Runewright design system

Version 1, 26 December 2026. This document belongs to the [concept](runewright-concept.md) and to the [UI spec](ui-spec.md).

## Contents

1. [Purpose](#1-purpose)
2. [Principles](#2-principles)
3. [Color](#3-color)
4. [Text](#4-text)
5. [Space, size and shape](#5-space-size-and-shape)
6. [Icons](#6-icons)
7. [Movement](#7-movement)
8. [Components](#8-components)
9. [The graph](#9-the-graph)
10. [The page preview](#10-the-page-preview)
11. [Words](#11-words)
12. [Accessibility](#12-accessibility)
13. [How to build it](#13-how-to-build-it)
14. [Checks](#14-checks)
15. [Changes from the boards](#15-changes-from-the-boards)

## 1. Purpose

This document defines how Runewright looks and how its parts behave. It is written for the people who build the app. The UI spec says which screens exist and what they do. This document says how they are drawn.

The values come from the 14 boards on the [canvas](https://claude.ai/artifact/3HUWThU8txK4kjwWXvxdzq). The canvas is private, so only its owner can open the link. The boards were drawn one after another, so they use more sizes than an app needs, e.g., 21 font sizes. This document reduces them. If a board and this document differ, this document is right.

## 2. Principles

- **The document is the proof.** Every fact is one click away from the sentence it comes from. A quote is always shown with its document and page.
- **Color has a meaning.** Green marks what a person has selected and the main action. Ochre marks what waits for a person. The other colors only show the kind of a thing.
- **One main action per view.** Each view has at most one filled green button.
- **The state is always visible.** A person can see what was found by the model, what a person has changed and what is still a draft.
- **Nothing is lost.** Each change can be undone, and the app says what will happen before a larger change.
- **Movement explains.** Things move only to show where they come from or that a run is working.

## 3. Color

### Base colors

The contrast is measured on white. Text needs at least 4.5 to 1. Lines and icons that a person must see need at least 3 to 1.

| Token | Value | Use | Contrast |
|---|---|---|---|
| `ground` | `#F2F4F3` | Background of the page | |
| `surface` | `#FFFFFF` | Cards, panels, fields | |
| `row-hover` | `#EEF3F1` | Row under the pointer | |
| `line` | `#DCE2DF` | Lines between areas, only for decoration | 1.3 |
| `line-strong` | `#C1CBC6` | Border of quiet buttons that also have a text | 1.7 |
| `line-control` | `#7C8F87` | Border of fields and checkboxes, relations in the graph | 3.4 |
| `ink` | `#12201C` | Titles and normal text | 16.8 |
| `ink-muted` | `#52615B` | Second line of text, labels | 6.5 |
| `ink-faint` | `#5D6D66` | Placeholders and counters | 5.5 |
| `accent` | `#0B6B58` | Main button, selection, links | 6.5 |
| `accent-dark` | `#084F41` | Hover and pressed state of the accent, text on `accent-soft` | 9.5 |
| `accent-soft` | `#E1F0EB` | Background of a selected row or a hint | |
| `accent-line` | `#A9CFC3` | Line under a word that the model has found | |

### Colors for states

| Token | Value | Use | Contrast |
|---|---|---|---|
| `wait` | `#8A5200` | Something waits for a person | 6.4 on white |
| `wait-dark` | `#744400` | Text on `wait-soft` | 6.9 on `wait-soft` |
| `wait-soft` | `#FBEBCB` | Background of a hint or a counter | |
| `danger` | `#A5402E` | Errors and actions that delete something | 6.2 on white |
| `danger-soft` | `#F8F0EE` | Background of an error message | |

There is no separate color for success. A finished step uses the accent and a check mark.

### Colors on the process dock

The process dock has the background `dock-ground`, `#12201C`, so it needs lighter colors.

| Token | Value | Use | Contrast on `dock-ground` |
|---|---|---|---|
| `dock-accent` | `#6FD6BC` | Progress and main button | 9.6 |
| `dock-wait` | `#F0B65A` | The run waits for a person or has stopped | 9.2 |
| `dock-muted` | `#A9B9B3` | Second line of text | 8.2 |
| `dock-line` | `#657A71` | Border of buttons | 3.7 |
| `dock-track` | `#33463F` | Part of the progress line that is still open | |

### Colors for the kinds of things

Each top level type of an ontology gets one of eight colors. A type below it uses the same color. The fill is the same color with 8% strength on white.

| Token | Line and icon | Fill | Example from the SICK ontology |
|---|---|---|---|
| `kind-1` | `#4B4A94` | `#F1F1F6` | Device |
| `kind-2` | `#2D5B92` | `#EEF2F6` | Component, Accessory, Software |
| `kind-3` | `#17697B` | `#ECF3F4` | Specification, Interface |
| `kind-4` | `#5A6A1E` | `#F2F3ED` | Standard |
| `kind-5` | `#95590A` | `#F7F2EB` | Fault, Indicator |
| `kind-6` | `#A5402E` | `#F8F0EE` | Hazard |
| `kind-7` | `#97395F` | `#F7EFF2` | Role |
| `kind-8` | `#774089` | `#F4F0F6` | Procedure |

All eight colors reach at least 5 to 1 on their own fill.

- Green is not in this list, because it always means "selected".
- Color alone never shows the kind. An icon and a name are always next to it.
- The app gives the colors in the order of the types in the file. If there are more than eight top level types, the colors start again, and the icon shows the difference.
- A person can change the color and the icon of a type. The app stores this choice with the positions of the nodes and not in the ontology file.

### Rules

- A component uses a token and never a color value.
- Do not put text on a color that is not in one of the tables.
- Do not use a gradient.

## 4. Text

### Fonts

| Use | Font | Fallback |
|---|---|---|
| All text | Hanken Grotesk, 400 to 700 | Helvetica Neue, Arial, sans-serif |
| Counters of a run, ids, positions on a page | Geist Mono, 400 and 500 | ui-monospace, Menlo, monospace |

Both fonts have the license OFL 1.1. The app delivers them itself, with the packages `@fontsource-variable/hanken-grotesk` and `@fontsource-variable/geist-mono`. It never loads fonts from Google, because the browser of a customer would then contact another company when it opens the shared link. The template loads Roboto from Google today, so this has to change.

### Sizes

| Token | Size and line height | Weight | Use |
|---|---|---|---|
| `text-xs` | 12 / 16 px | 500 | Labels in the graph, counters |
| `text-sm` | 13 / 18 px | 400 | Second line, sources, table cells |
| `text-md` | 14 / 20 px | 400 | Normal text and buttons |
| `text-lg` | 15 / 22 px | 400 | Quotes and navigation |
| `title-sm` | 17 / 24 px | 700 | Title of a card or a panel |
| `title-md` | 20 / 26 px | 700 | Title of a dialog or an answer |
| `title-lg` | 26 / 32 px | 700 | Title of a page |
| `title-xl` | 34 / 40 px | 700 | Question in the workshop |

- No text is smaller than 12 px. Only the initials in a person's circle may be 11 px.
- Buttons, labels and selected rows have the weight 600.
- `title-md` and larger have a letter spacing of -0.02 em. All other text has none.
- A line of running text has at most 75 characters.
- Numbers in tables have the same width, with `font-variant-numeric: tabular-nums`.

## 5. Space, size and shape

**Space.** All distances are 4, 8, 12, 16, 24 or 32 px. Use 8 px inside a group, 16 px between groups and 24 px at the edge of a page.

**Height of controls.**

| Token | Height | Use |
|---|---|---|
| `control-md` | 44 px | Buttons, fields and rows |
| `control-sm` | 36 px | Toolbars above the graph and the page |
| `chip` | 26 px | Small labels with an icon |

A control is never smaller than 24 by 24 px, because the accessibility rules (WCAG 2.2, level AA) ask for this size.

**Rounded corners.**

| Token | Radius | Use |
|---|---|---|
| `radius-xs` | 4 px | Marks in a text, progress lines |
| `radius-sm` | 8 px | Small labels, buttons in a toolbar |
| `radius-md` | 10 px | Buttons and fields |
| `radius-lg` | 14 px | Cards and panels |
| `radius-xl` | 18 px | Dialogs |

**Shadows.** Cards on the page have a line and no shadow.

| Token | Value | Use |
|---|---|---|
| `shadow-raised` | `0 2px 8px rgba(18,32,28,.06)` | Toolbars above the graph |
| `shadow-page` | `0 1px 2px rgba(18,32,28,.12), 0 10px 30px rgba(18,32,28,.08)` | The page of a document |
| `shadow-float` | `0 12px 34px rgba(18,32,28,.09)` | Menus and hints |
| `shadow-dialog` | `0 30px 80px rgba(18,32,28,.35)` | Dialogs |

## 6. Icons

All icons come from Lucide. Reflex already contains them (`rx.icon`, lucide-react 1.26.0). The license of Lucide is ISC.

- The size is 16 px in text, 18 px in buttons and 20 px in the graph.
- The line width is 2 px.
- An icon without a text needs a name for screen readers and a hint on hover.

### Icons for actions

| Action | Icon | Action | Icon |
|---|---|---|---|
| Upload | `upload` | Undo, redo | `undo_2`, `redo_2` |
| New, add | `plus` | Draw a relation | `link` |
| Search | `search` | Join two things | `merge` |
| Share | `share_2` | Keep two things apart | `split` |
| Close | `x` | Show the source | `quote` |
| Start, pause | `play`, `pause` | Compare versions | `git_compare` |
| Edit | `pencil` | Remove | `trash_2` |

### Icons for types

| Type | Icon | Type | Icon |
|---|---|---|---|
| Device | `box` | Fault | `zap` |
| Component | `cpu` | Indicator | `lightbulb` |
| Accessory | `puzzle` | Hazard | `triangle_alert` |
| Standard | `badge_check` | Role | `user` |
| Specification | `gauge` | Software | `code_xml` |
| Interface | `plug` | Procedure | `wrench` |

Other projects have other types. The app has a fixed list of about 40 icons with the words that they fit, e.g., `door_open` for "room". Code looks for the name of the type and its synonyms in this list. If nothing fits, the type gets the icon `shapes`, and a person can choose another one.

## 7. Movement

| Token | Duration | Use |
|---|---|---|
| `move-fast` | 150 ms | Change of a color on hover |
| `move-base` | 250 ms | A panel or a dialog appears and moves up by 10 px |
| `move-join` | 460 ms | Two circles move together after joining |
| `move-run` | 1.4 s, repeated | Line of the step that is running |

- The curve is `cubic-bezier(.2,.7,.2,1)`.
- Only a running process repeats a movement. It stops when the run is paused.
- If a person has asked the system for less movement, all movements are off. The result is then shown at once.

## 8. Components

The app uses the components of `appkit_mantine` (`mn`). A component of our own is only built where `mn` has none. Pages use the components of this list and never set colors or sizes themselves. Our own components and all buttons are functions in `runewright_ui.kit`.

### General components

| Component | Based on | Rules |
|---|---|---|
| Main button | `mn.button` | Filled with `accent`. At most one per view. The text is a verb with an object, e.g., "Add the relation". |
| Second button | `mn.button`, variant `default` | White with the line `line-strong`. On hover, the line is `accent`. |
| Quiet button | `mn.button`, variant `subtle` | No line. For "Decide later" and similar actions. |
| Button that deletes | `mn.button`, color `danger` | Never the first button. It needs a second click that names what is deleted. |
| Icon button | `mn.action_icon` | 36 px in a toolbar, 44 px alone. |
| Field | `mn.text_input`, `mn.textarea`, `mn.select` | The label is above the field. An error is below it and says how to correct it. |
| Choice between 2 to 4 views | `mn.segmented_control` | E.g., "Page" and "As read". |
| Kind label | own, from `mn.badge` | Icon and name of a type, with the colors of the kind. |
| State label | own, from `mn.badge` | "Found by the model", "Checked by Lena K.", "Added by you", "Joined by you", "Draft". |
| Counter | own, from `mn.badge` | Number on `wait-soft`. It is hidden at 0. |
| Card | own, from `mn.paper` | White, line, `radius-lg`, 16 px inside. |
| Table | own, from `mn.table` | The header stays visible. Numbers are on the right and have the same width. |
| Dialog | `mn.modal` | At most 740 px wide. Escape closes it. The first field has the focus. |
| Side panel on small screens | `mn.drawer` | Has the same content as the panel on a large screen. |
| Short message | `mn.notifications` | For results that need no answer. It offers "Undo" if there is something to undo. |
| Empty view | `mn.empty_state` | One sentence that says why it is empty, and one button. |
| Loading | `mn.skeleton` | In the shape of the content. It appears after 300 ms. |
| Person | `mn.avatar` | Initials and a hint with the name. At most three, then "and 2 more". |

### Components that belong to Runewright

| Component | Purpose | Parts and rules |
|---|---|---|
| Page header | Same on every page of a project | Logo, project switch, five tabs, people who are here, "Share", own profile. 60 px high. |
| Process dock | Shows the run on every page of the project | See the table of its states below. |
| Hexagon | Shows progress of a project or a run | Six sides for the six steps. A finished step is a full side, the running step is a part of a side. |
| Page map | Shows where in a document something was found | One bar per page. The height shows the number of records. A click opens the page. |
| Quote | A sentence from a document | Quotation marks, the words in bold that the fact comes from, below it the document and page. |
| Question row | A test question | Text, result as "right" or "wrong", and the version. |
| Answer | Answer to a question | The answer first, then the facts from the graph, then the sentences from the text. |
| Change strip | Shows the last change | One line with what was changed, "Undo" and an optional reason. |
| Comparison | Two things with the same name | Two cards to choose from, the result in one sentence, two buttons. |
| Decision card | One possible answer | Title, one line with the effect, selected state. |
| Run line | One step of a run | Number, name, state and one result. |

### States of the process dock

| State | Color | Text | Buttons |
|---|---|---|---|
| Nothing runs | White, 48 px high | "No run in progress" and the last result | "Start a run" |
| Running | `ink`, progress in `dock-accent` | What is being read now | "Open run" |
| Paused | `ink`, no movement | Who paused it and where it continues | "Resume" |
| Your turn | `ink`, step in `dock-wait` | How many decisions are open | "Decide now" |
| Stopped | `ink`, step in `dock-wait` | Why it stopped and what is saved | "Keep results", "Raise the limit" |
| Finished | `ink`, all steps done | The new version | "Download", "See what changed" |

### States of every control

Each control has these states: normal, hover, focus, pressed, disabled and busy. A busy button keeps its width and shows a small wheel. A disabled button has a hint that says what is missing, e.g., "Choose a relation first."

The focus is a line of 2 px in `accent` with a gap of 2 px. On the process dock, it has the color `dock-accent`.

## 9. The graph

### Circles

| Part | Rule |
|---|---|
| Thing | Circle of 40 px, filled with the kind color at 8%, line of 1.5 px in the kind color, icon of 20 px |
| Main thing of the page | Circle of 54 px |
| Type | Radius of 20 px plus 0.3 times the square root of the number of its things |
| Selected | Filled with `accent`, white icon, and two rings outside, 6 px of `#DCEDE7` and 1 px of `#9CC7BA` |
| From another page | White circle with a line, no fill |
| Not connected to the selection | 40% strength |
| Name | `text-sm`, weight 600, below the circle, at most 118 px wide, then cut with "…" and a hint with the full name |

### Lines

| Part | Rule |
|---|---|
| Agreed, or found by the model | Solid, 1.5 px, `line-control`. It is `#4F665D` when it touches the selection. |
| Proposed, or added since the last version | Dashed, 5 px and 3.5 px |
| Same name | Dotted, `wait`, no arrow |
| Direction | Arrow at the end |
| Name of the relation | On a white label. It is always visible for the selection, and on hover for the others. |
| Relation of a type with itself | Loop on the side with the most space |

### Behavior

- A click selects a thing or a relation, and the panel shows its data. A click on the background ends the selection.
- A double click on the background adds a thing.
- A relation can be drawn by dragging from one circle to another, or by choosing "Draw a relation" and then the two things.
- Dragging a circle onto another one with the same name opens the comparison.
- Circles do not move by themselves. A new thing gets a free place.
- A connecting line runs from the selected thing to its word on the page. It is hidden when the word is not visible.
- At most 40 things are drawn at the same time. The rest is in one circle per type, e.g., "358 more specifications", and in the list. In the STULZ set, 51 of 406 pages have more than 40 things, and one page has 398.

A list shows the same things and relations as the graph. A person can switch between both, and every action also works in the list. The list is the way to work with the keyboard or a screen reader, because Cytoscape paints the graph as one picture.

For the same reason, the graph cannot use CSS variables. It gets its color values from `tokens.py`.

## 10. The page preview

- The page is a white sheet with `shadow-page` on the background `ground`.
- A word that the model has found has a line below it in `accent-line`. The selected word has the background `accent-soft` and a border in `accent`.
- "As read" shows what the program has read from the page, in the same order. Tables stay tables.
- If the place of a fact is not known, the page opens without a mark, and the quote is shown above it with the text "The place on the page is not known".
- PDF, Word, PowerPoint, Excel, CSV, HTML and images have the same frame, with the page, the zoom and the pages on the side.

## 11. Words

### Language

The team works in English. The workshop and the shared link use the language of the customer, which is German at first. All texts are in language files and not in the code.

### Rules for texts

- Write short sentences with everyday words.
- Say what happens and not how it works, e.g., "Reading page 26" and not "Extraction job running".
- Start a button with a verb. Do not use "OK" or "Submit".
- An error says what happened, what is saved and what to do next.
- Name the person or the program that did something, e.g., "Checked by Lena K."
- Do not use an exclamation mark.

### Fixed words

| Use | Do not use |
|---|---|
| thing | node, entity, instance |
| relation | edge, triple, link |
| type | class, concept |
| page, sentence, quote | chunk, passage |
| run | job, pipeline |
| draft, version | branch, snapshot |
| Join them, They are different | merge, reject |
| found by the model | extracted, predicted |

The customer never sees technical names such as `HAS_FAULT`. The label from the ontology is used, e.g., "hat Störung".

### Numbers and dates

| Kind | English | German |
|---|---|---|
| Number | 4,530 | 4.530 |
| Share | 64 of 67 | 64 von 67 |
| Date | 25 December 2026 | 25. Dezember 2026 |
| Time of a recent event | 4 minutes ago | vor 4 Minuten |
| Cost | $0.21 | 0,21 $ |

A result is shown as "64 of 67" and not only as a percentage, because the number of questions is small.

## 12. Accessibility

The goal is WCAG 2.2, level AA.

- Everything works with the keyboard, also adding and joining things.
- The order of the focus follows the order on the screen. A dialog keeps the focus and gives it back when it closes.
- Results of an action are announced to screen readers, e.g., "Relation added".
- Each view has one title of the first level and named areas.
- The interface can be used at 200% zoom without scrolling to the side, from a width of 1280 px.
- Dragging is never the only way to do something.

## 13. How to build it

### Files

```text
components/runewright-ui/src/runewright_ui/
  design/
    tokens.py              all values of sections 3 to 7
    theme.py               Mantine theme, built from the tokens
    plugin.py              adds the CSS variables and fonts to each page
    icons.py               fixed list of icons for types
    gallery.py             content of the page /design
  kit/                     components of section 8
  texts/                   en.json and de.json
assets/css/
  runewright.css           the rules that the theme cannot set
```

`tokens.py` is the only place with color values. `plugin.py` turns its values into CSS variables with the prefix `--rw-` at each build, so no file has to be written by hand. The [README of the package](../components/runewright-ui/README.md) shows how to change a color and how to add a text.

### Theme

The app sets the theme once, before it creates `rx.App`. mail-archive does this in the same way.

```python
from runewright_ui.design.theme import set_runewright_theme

set_runewright_theme()

app = rx.App(...)
```

`theme.py` takes all values from `tokens.py`. The theme can only set a default if appkit-mantine does not send its own value. `mn.table` always sends its own values, so pages use `kit.table` instead.

Mantine takes some colors from the gray list that do not fit here. The style sheet therefore sets these variables:

| Variable of Mantine | Value | Reason |
|---|---|---|
| `--mantine-color-placeholder` | `ink-faint` | The default would have a contrast of 3.4 |
| `--mantine-color-success` | `accent` | There is no separate color for success |
| `--input-bd` | `line-control` | The default would have a contrast of 1.7 |
| `--mantine-color-red-light-color` | `danger` | The default is almost black |
| `--mantine-color-blue-text` | `accent` | The links on the login pages are blue in appkit-user |

Mantine sets `--input-bd` on each field and not once for the page, so the style sheet has to set it there too. I checked these names in the running app with Mantine 9.9.0.

### Dark mode

The app follows the setting of the operating system. A person can switch with the button in the navigation, and the browser keeps the choice. The tokens have names for their use and not for their color, so both modes use the same rules. `DARK_COLORS` and `DARK_KINDS` in `tokens.py` have the values of section 3 for dark mode. Reflex puts the class `dark` on the page, and Mantine gets the same mode from Reflex.

| Token | Light | Dark |
|---|---|---|
| `ground` | `#F2F4F3` | `#0C1512` |
| `surface` | `#FFFFFF` | `#12201C` |
| `ink` | `#12201C` | `#E9EFEC` |
| `accent` | `#0B6B58` | `#6FD6BC` |
| `wait` | `#8A5200` | `#F0B65A` |
| `danger` | `#A5402E` | `#E8907E` |

Text on a filled button has the color `surface`, so it is white in light mode and dark in dark mode. The process dock has its own token `dock-ground` and stays dark in both modes. The brand panel of the login page stays green.

## 14. Checks

These checks run with `task test`:

- The app uses only CSS variables that `tokens.py` defines.
- Each pair of text and background in section 3 reaches its contrast.
- No file outside `design/` contains a color value or a font size.
- No file loads something from another server.
- All icons of section 6 exist in the installed version of Lucide.
- All texts exist in English and German.

A page `/design` shows all components in all states. It exists only in development. A person compares it with this document after each change of the design system.

## 15. Changes from the boards

| Board | Now | Reason |
|---|---|---|
| 21 font sizes | 8 sizes | Fewer rules |
| Text with 10 and 11 px | 12 px | Too small to read |
| Border of fields `#C1CBC6` | `#7C8F87` | Contrast of 1.7, needed are 3 |
| Lines in the graph `#94A39C` | `#7C8F87` | Contrast of 2.6, needed are 3 |
| Faint text `#6B7A74` | `#5D6D66` | Contrast of 4.1 on `ground`, needed are 4.5 |
| Buttons on the dock with the line `#4A5E56` | `#657A71` | Contrast of 2.4, better are 3 |
| 16 different corners | 5 corners | Fewer rules |
| Fonts from Google | Fonts from the app | No contact with another company |
