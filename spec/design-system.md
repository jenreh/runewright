# Runewright design system

Version 2, 28 December 2026. This document belongs to the [concept](runewright-concept.md) and to the [UI spec](ui-spec.md).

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
15. [What the boards leave open](#15-what-the-boards-leave-open)

## 1. Purpose

This document defines how Runewright looks and how its parts behave. It is written for the people who build the app. The UI spec says which screens exist and what they do. This document says how they are drawn.

The values come from the 14 boards on the [canvas](https://claude.ai/artifact/3HUWThU8txK4kjwWXvxdzq). The canvas is private, so only its owner can open the link. The app must look exactly like the boards. If a board and this document differ, the board is right, and this document has to be corrected. Section 15 lists what the boards do not show or what the app cannot take over.

## 2. Principles

- **The document is the proof.** Every fact is one click away from the sentence it comes from. A quote is always shown with its document and page.
- **Color has a meaning.** Green marks what a person has selected and the main action. Ochre marks what waits for a person. The other colors only show the kind of a thing.
- **One main action per view.** Each view has at most one filled green button.
- **The state is always visible.** A person can see what was found by the model, what a person has changed and what is still a draft.
- **Nothing is lost.** Each change can be undone, and the app says what will happen before a larger change.
- **Movement explains.** Things move only to show where they come from or that a run is working.

## 3. Color

### Base colors

The contrast is measured on white. The rules for accessibility ask for 4.5 to 1 for text, and for 3 to 1 for lines and icons that a person must see. Some colors of the boards have less. Section 12 names them.

| Token | Value | Use | Contrast |
|---|---|---|---|
| `ground` | `#F2F4F3` | Background of the page | |
| `surface` | `#FFFFFF` | Cards, panels, fields | |
| `row-hover` | `#EEF3F1` | Row under the pointer | |
| `control-ground` | `#E9EEEC` | Background of a choice between views | |
| `track` | `#CFD8D4` | Part of a progress that is still open | |
| `line` | `#DCE2DF` | Lines between areas, only for decoration | 1.3 |
| `line-strong` | `#C1CBC6` | Border of fields, white buttons and choice cards, open side of a hexagon | 1.7 |
| `line-dashed` | `#9FB0A9` | Dashed border of an area that a person can fill | 2.3 |
| `line-graph` | `#94A39C` | Relations in the graph | 2.6 |
| `line-control` | `#7C8F87` | Border of checkboxes, switch that is off | 3.4 |
| `ink` | `#12201C` | Titles and normal text | 16.8 |
| `ink-read` | `#26332E` | Text that the program has read from a page | 13.2 |
| `ink-muted` | `#52615B` | Second line of text, labels | 6.5 |
| `ink-faint` | `#6B7A74` | Counters, only on `surface` | 4.5 |
| `placeholder` | `#757575` | Example in an empty field | 4.6 |
| `accent` | `#0B6B58` | Main button, selection, links | 6.4 |
| `accent-dark` | `#084F41` | Hover and pressed state of the accent, text on `accent-soft` | 9.5 |
| `accent-soft` | `#E1F0EB` | Background of a selected row or a hint | |
| `accent-line` | `#A9CFC3` | Line under a word that the model has found | |
| `accent-mark` | `#CFE7DF` | Background of a word that a run has just found | |

### Colors for states

| Token | Value | Use | Contrast |
|---|---|---|---|
| `wait` | `#8A5200` | Something waits for a person | 6.4 on white |
| `wait-dark` | `#744400` | Text on `wait-soft` | 6.9 on `wait-soft` |
| `wait-mark` | `#D9932B` | Diamond before something that waits. A text is always next to it. | 2.6 on white |
| `wait-soft` | `#FBEBCB` | Background of a hint or a counter | |
| `danger` | `#A5402E` | Errors and actions that delete something | 6.2 on white |
| `danger-soft` | `#F8F0EE` | Background of an error message | |

There is no separate color for success. A finished step uses the accent and a check mark.

### Colors on the process dock

The process dock has the background `dock-ground`, `#12201C`, so it needs lighter colors.

| Token | Value | Use | Contrast on `dock-ground` |
|---|---|---|---|
| `dock-text` | `#FFFFFF` | First line of text | 16.8 |
| `dock-accent` | `#6FD6BC` | Progress and main button | 9.6 |
| `dock-wait` | `#F0B65A` | The run waits for a person or has stopped | 9.2 |
| `dock-muted` | `#A9B9B3` | Second line of text | 8.2 |
| `dock-line` | `#4A5E56` | Border of buttons | 2.4 |
| `dock-track` | `#33463F` | Part of the progress line that is still open | |
| `dock-ring` | `#3A4D46` | Side of the hexagon for a step that is still open | |

### Colors of people

A person has the same color everywhere. It depends only on the account. The initials on it are white.

| Token | Value | Token | Value |
|---|---|---|---|
| `person-1` | `#0B6B58` | `person-4` | `#97395F` |
| `person-2` | `#2E4A8A` | `person-5` | `#774089` |
| `person-3` | `#8A5200` | `person-6` | `#17697B` |

The boards show three people. The other three colors come from the kinds of things.

### Colors of the picture on a project card

| Token | Value | Use |
|---|---|---|
| `picture-ground` | `#E6EEEB` | Background |
| `picture-line` | `#B5C6BF` | Lines between the small circles |
| `picture-ring` | `#5D6D66` | Line of the small circles |

The large circle and its lines have the color `accent`. While a run is working, the picture has the colors of the process dock.

### Colors of the page Documents

| Token | Value | Use |
|---|---|---|
| `preview-ground` | `#E6EBE9` | Background behind the page of a document |
| `map-tick` | `#B9C6C0` | Line below each bar of the page map |
| `sketch-line` | `#B4C0BB` | Text in the small picture of a page |
| `sketch-box` | `#7F918A` | Border of a table or a figure in it |
| `sketch-fill` | `#EDF1EF` | Inside of a table or a figure in it |
| `document-1` | `#1F5FBF` | Picture of a PDF file |
| `document-2` | `#7B8A84` | Picture of a CSV file, an HTML file or an image |
| `document-3` | `#3E4C46` | Picture of a Word, Excel or PowerPoint file |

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

The number in a name is the size in px.

| Token | Size and line height | Weight | Letter spacing | Use |
|---|---|---|---|---|
| `text-10` | 10 / 14 px | 700 | none | Initials in a circle of 24 or 28 px |
| `text-11` | 11 / 15 px | 700 | none | Initials in a circle of 30 px |
| `text-12` | 12 / 16 px | 500 | none | Labels in the graph, counters, small field labels |
| `text-13` | 13 / 18 px | 400 | none | Second line, sources, small labels |
| `text-14` | 14 / 20 px | 400 | none | Normal text, buttons, table cells |
| `text-15` | 15 / 20 px | 400 | none | Navigation, text in a field, quotes |
| `text-16` | 16 / 22 px | 400 | none | Answers |
| `text-18` | 18 / 27 px | 400 | none | Longer text for the customer |
| `title-15` | 15 / 20 px | 700 | none | Label of a field, state of the process dock |
| `title-16` | 16 / 21 px | 700 | none | Title of a small panel, name of a document |
| `title-17` | 17 / 22 px | 700 | -0.01 em | Name next to the logo |
| `title-18` | 18 / 24 px | 700 | -0.01 em | Title of a panel |
| `title-19` | 19 / 27 px | 700 | none | Question in a list for the customer |
| `title-20` | 20 / 26 px | 700 | -0.01 em | Title of an answer |
| `title-21` | 21 / 26 px | 700 | -0.015 em | Title of a project card |
| `title-22` | 22 / 20 px | 700 | -0.02 em | Result of a test |
| `title-24` | 24 / 30 px | 700 | -0.015 em | Title of a dialog |
| `title-26` | 26 / 32 px | 700 | -0.02 em | Title of a run |
| `title-28` | 28 / 34 px | 700 | -0.02 em | Title of a decision |
| `title-30` | 30 / 36 px | 700 | -0.02 em | Title of a page |
| `title-32` | 32 / 68 px | 500 | -0.015 em | Sentence to read in the workshop and on the page Runs |
| `title-34` | 34 / 40 px | 700 | -0.025 em | Title of the page Projects |
| `title-42` | 42 / 48 px | 700 | -0.03 em | Question in the workshop |
| `title-52` | 52 / 60 px | 700 | -0.03 em | Title of the page for the customer |

- Only the initials in a person's circle are smaller than 12 px. A hint shows the full name.
- Buttons, labels and selected rows have the weight 600.
- The app leaves the smoothing of the letters to the browser. With the default of Mantine, they would be thinner on a Mac than on the boards.
- A line of running text has at most 75 characters.
- Numbers in tables have the same width, with `font-variant-numeric: tabular-nums`.

## 5. Space, size and shape

**Space.** General components use distances of 4, 8, 12, 16, 24 and 32 px. A page takes the exact distances of its board, e.g., 20 px between the project cards.

**Height of controls.**

| Token | Height | Use |
|---|---|---|
| `control-lg` | 46 px | Fields, and the button next to a field |
| `control-md` | 44 px | Buttons and rows |
| `control-sm` | 40 px | Buttons and fields in a panel or a toolbar |
| `chip` | 24 px | Small labels |

A control is never smaller than 24 by 24 px, because the accessibility rules (WCAG 2.2, level AA) ask for this size.

**Rounded corners.**

The boards use these radii: 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16 and 18 px. The token has the number in its name, e.g., `radius-14`. These are the most common ones:

| Radius | Use |
|---|---|
| 3 px | Progress lines |
| 6 px | Checkboxes |
| 7 px | Small labels |
| 8 px | Chosen part of a choice between views |
| 10 px | Buttons and fields |
| 13 px | Choice cards |
| 14 px | Cards |
| 18 px | Dialogs |

**Shadows.** Cards on the page have a line and no shadow.

| Token | Value | Use |
|---|---|---|
| `shadow-raised` | `0 2px 8px rgba(18,32,28,.06)` | Toolbars above the graph |
| `shadow-hover` | `0 8px 24px rgba(18,32,28,.1)` | A card that is a link, under the pointer |
| `shadow-page` | `0 1px 2px rgba(18,32,28,.12), 0 10px 30px rgba(18,32,28,.08)` | The page of a document |
| `shadow-control` | `0 6px 20px rgba(18,32,28,.14)` | The bar with the pages and the zoom |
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
| Second button | `mn.button`, variant `default` | White with the line `line-strong`. On hover, the line is `accent`. If it leads to the open page, it is filled with `ink`. |
| Quiet button | `mn.button`, variant `subtle` | No line. For "Decide later" and similar actions. |
| Button that deletes | `mn.button`, color `danger` | Never the first button. It needs a second click that names what is deleted. |
| Icon button | `mn.action_icon` | 40 px in a toolbar, 44 px alone. |
| Field | `mn.text_input`, `mn.textarea`, `mn.select` | The label is above the field. An error is below it and says how to correct it. |
| Choice between 2 to 4 views | `mn.segmented_control` | E.g., "Page" and "As read". 42 px high, with the chosen part in white. |
| Choice cards | own, from `mn.radio.card` | For 2 to 4 options that need an explanation. The chosen card has the line `accent` and the background `accent-soft`. A card that nobody can choose now has the background `ground` and muted text, and its explanation says why. |
| Kind label | own, from `mn.badge` | Icon and name of a type, with the colors of the kind. |
| State label | own, from `mn.badge` | "Found by the model", "Checked by Lena K.", "Added by you", "Joined by you", "Draft". |
| Counter | own, from `mn.badge` | Number on `wait-soft`. It is hidden at 0. |
| Card | own, from `mn.paper` | White, line, 14 px radius, 22 px above and 24 px beside the content. |
| Table | own, from `mn.table` | The header stays visible. Numbers are on the right and have the same width. The first column starts at the edge. |
| Dialog | `mn.modal` | At most 740 px wide, 86 px below the top, over a veil that blurs the page by 6 px. The buttons are in the last row, below a line. The title and this row stay in view while the content between them scrolls. Escape closes it. The first field has the focus. |
| Side panel on small screens | `mn.drawer` | Has the same content as the panel on a large screen. |
| Menu | `mn.menu` | It keeps the sizes of Mantine: 14 px text, with 7 px above and 12 px beside it. The space of our theme would make it too small. It opens from a component of `appkit_mantine`. |
| Short message | `mn.notifications` | For results that need no answer. It offers "Undo" if there is something to undo. |
| Empty view | `mn.empty_state` | One sentence that says why it is empty, and one button. |
| Loading | `mn.skeleton` | In the shape of the content. It appears after 300 ms, and in the preview after 100 ms. |
| Person | own, from `mn.avatar` | White initials on the color of the person, with a white border and a hint with the name. 24, 28, 30 or 34 px. |
| People | own | Circles of 30 px that overlap by 4 px. At most three, then "and 2 more". |

### Components that belong to Runewright

| Component | Purpose | Parts and rules |
|---|---|---|
| Page header | Same on every page of a project | Logo with the name, project switch, five tabs, the other people who are here, "Share", own profile. 60 px high. A tab has no icon. The open one has a line of 2 px in `accent`. |
| Process dock | Shows the run on every page of the project | See the table of its states below. |
| Hexagon | Shows progress of a project or a run | Six sides for the six steps. A finished step is a green side, an open step is a gray one. |
| Project card | Leads to a project | The whole card is a link. Picture of the ontology, name, people, state and test result. |
| Page map | Shows where in a document something was found | One bar per page, at most 100 bars, 52 px high in total. In a longer document a bar shows the average of several pages. All bars have the same width. The height shows the number of records. A click opens the page, and the arrow keys turn to the next one. The bar of the open page has a line in the warning color. A bar is missing only if all its pages are empty. |
| Row of a document | One document of the list | Picture in the color of its type, name, two lines about it, page map, state and a menu for editors. The first line has the type and languages, the second the pages and what was found. The open one has the line `accent`, and the one under the pointer has the background `row-hover`. A click anywhere in the row opens the document, except on its buttons, its menu and the page map. |
| Long name | Name of a file that may not fit | At most two lines, then "…". A popover shows the whole name if a part is hidden. |
| Drop area | Takes files | Dashed line. It is always 143 px high and shows how far an upload is. |
| Small picture of a page | Leads to a page of the preview | 72 by 96 px with the number below it. It shows only the order of text, tables and figures. If not everything fits, the most frequent kind is left out first, so a table or a figure stays visible. All pages are in one list that scrolls and keeps the open page visible. The arrow keys turn the page. |
| Quote | A sentence from a document | Quotation marks, the words in bold that the fact comes from, below it the document and page. |
| Question row | A test question | Text, result as "right" or "wrong", and the version. |
| Answer | Answer to a question | The answer first, then the facts from the graph, then the sentences from the text. |
| Change strip | Shows the last change | One line with what was changed, "Undo" and an optional reason. |
| Comparison | Two things with the same name | Two cards to choose from, the result in one sentence, two buttons. |
| Decision card | One possible answer | Title, one line with the effect, selected state. |
| Step card | One step of a project on the page Runs | Hexagon with an icon, name, state and two lines with the result. The current step has the colors of the process dock, and its hexagon shows how far it is. A step that comes later has a dashed line. Six cards stand in one row from a width of 1400 px, and in two rows below it. |
| What is read now | The passage that a run reads at this moment | One sentence in 32 px. The words that were found have the background `accent-mark` and their type below them. A bar below it shows the relation and if it is allowed. |

### States of the process dock

| State | Color | Text | Buttons |
|---|---|---|---|
| Nothing runs | White | "No run in progress" and the last result | "Start a run" |
| Running | `ink`, progress in `dock-accent` | What is being read now | "Open run" |
| Paused | `ink`, no movement | Who paused it and where it continues | "Resume" |
| Your turn | `ink`, step in `dock-wait` | How many decisions are open | "Decide now" |
| Stopped | `ink`, step in `dock-wait` | Why it stopped and what is saved | "Keep results", "Raise the limit" |
| Finished | `ink`, all steps done | The new version | "Open run", and "Download" for a new draft. "See what changed" replaces "Open run" when versions can be compared. |

### States of every control

Each control has these states: normal, hover, focus, pressed, disabled and busy. A busy button keeps its width and shows a small wheel. A disabled button has half of its strength and a hint that says what is missing, e.g., "Choose a relation first."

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
| Name | `text-13`, weight 600, below the circle, at most 118 px wide, then cut with "…" and a hint with the full name |

### Lines

| Part | Rule |
|---|---|
| Agreed, or found by the model | Solid, 1.5 px, `line-graph`. It is `#4F665D` when it touches the selection. |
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

- The page is a white sheet with `shadow-page` on the background `preview-ground`. It stays white in dark mode.
- The pages stand one below the other with a space of 14 px (24 px between slides), and the reader scrolls through all of them. The page in the upper third of the preview is the open one.
- While a document or a page is loading, its white sheet is already there, with gray lines in place of the text. The sheet is as large as a page, so nothing jumps. This is the same for all types, and a screen reader says "The document is opening".
- At a zoom of 100%, a page is at most 540 px wide. "As read" is at most 560 px wide.
- The bar with the pages and the zoom is 9 px above the lower edge, in the middle of the page.
- A word that the model has found has a line below it in `accent-line`. The selected word has the background `accent-soft` and a border in `accent`.
- "As read" shows what the program has read from the page, in the same order. Tables stay tables.
- If the place of a fact is not known, the page opens without a mark, and the quote is shown above it with the text "The place on the page is not known".
- PDF, Word, PowerPoint, Excel, CSV, HTML and images have the same frame, with the page, the zoom and the pages on the side.

## 11. Words

### Language

The app starts in English, and a person can switch to German in the account menu or on the login page. The workshop and the shared link use the language of the customer, which is German at first. All texts are in language files and not in the code.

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

The goal is WCAG 2.2, level AA. The boards decide about the colors, and these spots do not reach the goal:

| Spot | Contrast | Needed |
|---|---|---|
| Border of fields and white buttons, `line-strong` on white | 1.7 | 3 |
| Dashed border, `line-dashed` on `ground` | 2.1 | 3 |
| Relations in the graph, `line-graph` on white | 2.6 | 3 |
| Diamond, `wait-mark` on white | 2.6 | 3 |
| Border of buttons on the process dock, `dock-line` | 2.4 | 3 |
| Faint text, `ink-faint` on white and on `ground` | 4.5 and 4.1 | 4.5 |

If a customer asks for level AA, change these values first in `tokens.py`. All other text reaches 4.5.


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
    tokens.css             the CSS variables, written by tokens.py
    runewright.css         the rules that the theme cannot set
    provider.py            puts the theme and the fonts around each page
    icons.py               fixed list of icons for types
    gallery.py             content of the page /design
  kit/                     components of section 8
  texts/                   en.json and de.json
```

`tokens.py` is the only place with color values. It writes them into `tokens.css` as CSS variables with the prefix `--rw-`, and a test fails if that file is out of date. The [README of the package](../components/runewright-ui/README.md) shows how to change a color and how to add a text.

### Theme

`with_design` in `provider.py` puts the theme around each page. Runewright can share a server with other apps, and they keep their own theme.

```python
from runewright_ui.design.provider import with_design


def page(content: rx.Component) -> rx.Component:
    return with_design(content)
```

`theme.py` takes all values from `tokens.py`. The theme can only set a default if appkit-mantine does not send its own value. `mn.table` always sends its own values, so pages use `kit.table` instead.

Mantine takes some colors from the gray list that do not fit here. The style sheet therefore sets these variables:

| Variable of Mantine | Value | Reason |
|---|---|---|
| `--mantine-color-placeholder` | `placeholder` | The default would have a contrast of 3.4 |
| `--mantine-color-success` | `accent` | There is no separate color for success |
| `--mantine-color-red-light-color` | `danger` | The default is almost black |
| `--mantine-color-blue-text` | `accent` | The links on the login pages are blue in appkit-user |

I checked these names in the running app with Mantine 9.9.0.

### Dark mode

The app follows the setting of the operating system. A person can switch with the button in the navigation, and the browser keeps the choice. The tokens have names for their use and not for their color, so both modes use the same rules. The boards show only light mode, so the dark values are our own. `DARK_COLORS` and `DARK_KINDS` in `tokens.py` have the values of section 3 for dark mode. Reflex puts the class `dark` on the page, and Mantine gets the same mode from Reflex.

| Token | Light | Dark |
|---|---|---|
| `ground` | `#F2F4F3` | `#0C1512` |
| `surface` | `#FFFFFF` | `#12201C` |
| `overlay` | ink at 50% | `#020504` at 76% |
| `dialog-ground` | `#FFFFFF` | `#1A2C26` |
| `dialog-line` | `#FFFFFF` | `#657A71` |
| `ink` | `#12201C` | `#E9EFEC` |
| `accent` | `#0B6B58` | `#6FD6BC` |
| `wait` | `#8A5200` | `#F0B65A` |
| `danger` | `#A5402E` | `#E8907E` |

In dark mode a shadow is hardly seen. A dialog therefore has a darker veil behind it, a lighter ground and a line around it.

Text on a filled button has the color `surface`, so it is white in light mode and dark in dark mode. The process dock has its own token `dock-ground` and stays dark in both modes. The brand panel of the login page stays green.

## 14. Checks

These checks run with `task test`:

- The app uses only CSS variables that `tokens.py` defines.
- Colors, text sizes and radii have the values of the boards.
- Each pair of text and background reaches its contrast, except for the spots in section 12.
- No file outside `design/` contains a color value or a font size.
- No file loads something from another server.
- All icons of section 6 exist in the installed version of Lucide.
- All texts exist in English and German.

A page `/design` shows all components in all states. It exists only in development. A person compares it with this document after each change of the design system.

## 15. What the boards leave open

| Topic | In the app | Reason |
|---|---|---|
| Fonts | The app delivers them itself. | The boards load them from Google. The browser of a customer would then contact another company. |
| Dark mode | Own values for every color | The boards show only light mode. |
| Hints, errors, menus and empty views | Rules of section 8 | The boards show few of them. |
| Data that does not exist yet | The page says so, e.g., "No test yet". | The boards show example data. The app must not invent results. |
| More than three people | Three more colors, and "and 2 more" | The boards show three people. |
