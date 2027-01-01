# Runewright UI: specification and build plan

Version 1, 26 December 2026. This document belongs to the [concept](runewright-concept.md) and to the [design system](design-system.md).

## Contents

1. [Purpose](#1-purpose)
2. [People and rights](#2-people-and-rights)
3. [Pages and navigation](#3-pages-and-navigation)
4. [Screens](#4-screens)
5. [Data that the UI needs](#5-data-that-the-ui-needs)
6. [Technical design](#6-technical-design)
7. [Security and privacy](#7-security-and-privacy)
8. [Speed](#8-speed)
9. [Build plan](#9-build-plan)
10. [Tests](#10-tests)
11. [Open decisions](#11-open-decisions)
12. [Differences from the concept and the boards](#12-differences-from-the-concept-and-the-boards)

## 1. Purpose

This document says which screens the app has, what a person can do there and in which order we build them. The three documents have different tasks:

| Document | Question |
|---|---|
| Concept | What does Runewright do, and which rules apply to the data? |
| UI spec | Which screens exist, and how are they built? |
| Design system | How do the screens look? |

The screens are drawn on 14 boards on the [canvas](https://claude.ai/artifact/3HUWThU8txK4kjwWXvxdzq). The canvas is private, so only its owner can open the link. The app must look exactly like the boards. If a board and this document differ in how something looks, the board is right. The data on the boards are examples.

### What the UI has to achieve

- A data scientist can turn a set of documents into a tested ontology without editing a file by hand.
- Every fact on the screen can be traced back to a sentence in a document.
- Several people can work in one project at the same time and see what the others have done.
- A customer can decide about the ontology without knowing the technical words.

### What is not part of version 1

- Editing on a phone. Only the shared link has a layout for phones.
- Chat with several questions in a row. Each question stands alone.
- Comments on documents.
- Drawings and plans. They follow in phase 5 of the concept.

## 2. People and rights

| Person | Work in the app | Language |
|---|---|---|
| Data scientist or AI engineer | Documents, analysis, graph, tests | English |
| Moderator from the team | Workshop with the customer | English, and German in the workshop view |
| Customer in the workshop | Answers questions on the screen of the moderator, has no account | German |
| Customer with the link | Reads the agreed version, has no account | German |

An administrator of the app creates the accounts. The template already has a page for this. An administrator also sets up the models that people can choose for an analysis, see [models](../docs/operations/models.md). Each project then has its own members with one of three roles:

| Action | Reader | Editor | Owner |
|---|---|---|---|
| See documents, graph, ontology, decisions and runs | yes | yes | yes |
| Ask a question | no | yes | yes |
| Upload documents, start and pause a run | no | yes | yes |
| Correct facts, edit types, make decisions | no | yes | yes |
| Hold a workshop | no | yes | yes |
| Release a version | no | no | yes |
| Create or close a shared link | no | no | yes |
| Invite people, change roles, delete the project | no | no | yes |

- A question costs money, because it calls the model. A reader therefore only sees the answers that others have stored.
- An administrator does not see the content of a project without being a member.
- A project always has at least one owner.
- The server checks the role for every action. The page also hides what a person may not do, but this is not a protection.

## 3. Pages and navigation

### Addresses

| Address | Screen | Access |
|---|---|---|
| `/projects` | Projects | signed in |
| `/p/[project_slug]/documents` | Documents | member |
| `/p/[project_slug]/workbench` | Workbench | member |
| `/p/[project_slug]/ontology` | Ontology | member |
| `/p/[project_slug]/decisions` | Decisions | member |
| `/p/[project_slug]/runs` and `/p/[project_slug]/runs/[run_number]` | Runs and one run | member |
| `/p/[project_slug]/share` | Share with the customer | owner |
| `/p/[project_slug]/workshop` | Workshop | editor, owner |
| `/s/[share_token]` | What the customer opens | everyone with the link |
| `/admin/models` | Models: services, keys and prices | administrator |
| `/admin/users`, `/profile`, `/login` and the pages for a new password | Come with the template | as today |

After signing in, a person comes to `/projects`. The start page of the template is removed.

Reflex creates a state variable for each part in square brackets. The names `project_slug`, `run_number` and `share_token` must therefore not be used for other variables of a state.

The place inside a page is also part of the address, e.g., `/p/sick/workbench?doc=im0077949&page=33&thing=n412`. A person can then send a link to a colleague, and the back button of the browser works.

### Frame of a project

```text
+--------------------------------------------------------------------------+
| Logo Runewright  Project v  Documents Workbench Ontology Decisions(3) Runs |  60 px
|                                         (AR)(TB) 2 others here  Share (JK) |
+--------------------------------------------------------------------------+
|                                                                          |
|  Content of the page                                                     |
|                                                                          |
+--------------------------------------------------------------------------+
| Process dock: state of the run, progress, one or two buttons             |
+--------------------------------------------------------------------------+
```

- The header and the process dock are the same on all pages of a project. They keep their state when a person changes the page.
- The project switch shows the last five projects and a search.
- The number next to "Decisions" is the number of open decisions.
- "2 others here" shows who else has this project open now. A click shows on which page they are. It is hidden if nobody else is here.
- "Share" is only there for owners, and "Start a run" only for editors and owners.
- The process dock has six states. The design system describes them.
- The workshop and the shared link have their own frame without tabs and without the process dock.

### Sizes of the window

| Width | Layout |
|---|---|
| 1280 px and more | All columns are visible. |
| 800 to 1279 px | The left column of the workbench becomes a panel that opens with a button. |
| Less than 800 px | Project pages show a note that they need a larger window. The shared link has its own layout. |

## 4. Screens

Each screen has the same parts in this chapter. "Done when" is the list that we check before the screen counts as finished.

These rules apply to all screens:

- While data is loading, the page shows the shape of the content.
- If something fails, the page says what happened, what is saved and what to do next. The rest of the page stays usable.
- If a page is empty, it says why and offers one button.
- A change is saved at once. There is no general "Save" button. Dialogs with several fields have their own button.
- All changes since the last released version are the draft. The page shows which facts and types belong to it.

### 4.1 Projects

**Purpose.** A person sees all projects and what waits for them.

**Parts**

- One card for each project with a small picture of its ontology, the number of documents and types, the members, the state and the last test result, e.g., "64 of 67 questions right, 7 more than text search alone". The whole card leads to the project. Before there is an ontology, the picture shows one dashed circle for each question.
- "Waiting for you" lists open decisions and stopped runs of all projects.
- "Your team" shows each person of the projects once, with the last news: what they have open now, or when they joined.
- "Start with a question" is a card with a field for questions. It shows the last two questions and how many are still missing.
- "Invite people" is in the header.

**Actions**

- Create a project. The person adds at least five questions that the finished system has to answer. Then "Create project" appears, and a dialog asks for the name, the languages and the profile (cloud or local). The questions can be corrected there.
- With the cloud profile, the page names the provider that receives the documents. The person must confirm that the customer has agreed. Without this, the project cannot be created.
- Invite people and change their role, in the dialog behind "Invite people".
- Delete a project, also from the dialog "Invite people". The dialog names everything that will be removed, and the person types the name of the project.

**Done when**

- A person only sees projects of which they are a member.
- A project with the cloud profile cannot be created without the confirmation, also not with a direct call to the server.
- After the deletion, no document, picture, stored answer or temporary graph of the project is left.

### 4.2 Documents

**Purpose.** A person sees which documents exist, what was found in them and what needs a check.

**Parts**

- List with name, type, pages, number of tables and figures, state and page map. The page map has one bar for each page and at most 100 bars. In a longer document a bar shows the average of several pages, and a click still opens every single page. A higher bar means that more was found there. A PDF file without tables and figures shows the number of passages instead, because the program does not find tables without lines. A name has at most two lines, and a popover shows all of it.
- Subject of each document, which is the device or topic that it is about.
- Filter "To check" for documents with empty pages, documents without text and files that were not read. PowerPoint files and images can be previewed, but their text is not read yet. Bad text on a scan is not recognized yet.
- Preview on the right with two views. "Page" shows the original, and "As read" shows what the program has read on the open page. In "Page", the reader scrolls through all pages of a PDF file and all slides. The address, the page map and the small pictures follow.
- Small pictures of all pages beside the preview. They scroll on their own and show whether a page has text, tables or figures.
- Upload with a button or by dropping files.

**Actions**

- Upload PDF, Word, PowerPoint, Excel, CSV, HTML and images.
- Confirm or correct the subject of a document.
- Open a document with a click anywhere in its row. The buttons, the menu and the page map in the row keep their own actions.
- Open a page from the page map.
- Open the same page in the workbench. This comes with the workbench in U4.
- Read a single document again, for example after the program has learned to find more. What was found before stays until the new result is there, and a confirmed subject is kept.
- Delete a document. A dialog says what gets lost.
- Delete a document. The dialog says how many records are lost, and later also how many facts and corrections.

**States of a document**

| State | Meaning |
|---|---|
| Waiting | It is uploaded, but not read. |
| Reading | The server is reading it. This begins after the upload and needs no model. |
| Read | All pages are read. |
| To check | At least one page has a problem. |
| Failed | The file cannot be opened. The reason is shown. |

**Done when**

- One file of each type can be uploaded and previewed.
- A file with a wrong ending is rejected, because the server checks the content and not the name.
- The same file uploaded twice is recognized.
- The page map works with a document of at least 400 pages.

### 4.3 Workbench

**Purpose.** This is the main screen. A data scientist works with one page of a document and the graph of this page.

**Parts**

| Column | Width at 1440 px | Content |
|---|---|---|
| Left | about 304 px | "New analysis", question field, documents, open decisions |
| Middle | at least 420 px | Preview of the page with the marked words |
| Right | at least 356 px | Graph, below it the details of the selected item |

A line runs from the selected thing in the graph to its word on the page. A person can change the width of the columns, and the app keeps the width for each person.

The graph has two views:

- "This page" shows the things and relations from the open page.
- "Types" shows the types of the ontology and their relations.

#### Look at a fact

- A click on a circle, a relation or a marked word selects the fact in all three places.
- The details show the type, the owner, the values, all sources with quotes, the state and the reason of a correction.
- A click on a source opens its page.
- The names of types and relations can be shown in English or German.

#### Correct a fact

The seven actions come from section 7 of the concept. The UI offers them like this:

| Action in the concept | In the UI |
|---|---|
| `add` | Double click on the background, or the button "Add a thing". For a relation, draw a line or choose two things. |
| `change` | Edit a field in the details. |
| `remove` | "Remove" in the details or the delete key. |
| `confirm` | "This is right" in the details. |
| `merge` | "Join them" in the comparison. |
| `keep_apart` | "They are different" in the comparison. |
| `withdraw` | "Take back" in the history of the fact. |

- A new relation only offers the names that the ontology allows for these two types. If none fits, the app offers to add the pair to the ontology.
- A new thing asks for its name and type. If words on the page are selected, they become its source.
- After each change, a line at the bottom says what was changed. It has a field for the reason and the button "Undo".
- "Undo" and "Redo" apply to the changes of this person since the page was opened. Each change is saved at once, so an undo writes `withdraw`.
- If another person has corrected the same fact in the meantime, the app shows their correction before it saves.

#### Compare two things with the same name

- The comparison opens when a person drags a thing onto another one with the same name, chooses "Compare" in the details or adds a relation to a thing whose name exists more than once.
- It shows both things with their values and sources side by side. The person chooses which one stays.
- Before saving, it says which value is dropped and how many relations are left out.
- If the two values differ, "They are different" is the first button.
- After joining, both circles move together. This takes less than half a second.

#### Ask a question

- The answer opens in the right column. It has the answer, the facts from the graph and the sentences from the text.
- Each fact and each sentence opens its page. A person can remove an entry that does not belong to the answer.
- If a relation is missing, the app shows the two things and offers "Add the relation". The person can then ask again with this draft and sees both answers next to each other.
- "Test all questions" starts a run with the test questions and the draft.
- "Save as a test question" stores the question with the right answer.
- The cost of a run is shown before it starts.

#### Start a new analysis

The dialog has three choices:

- Read the documents
- Look for new types
- Test with questions

The person chooses the documents and the model and sees an estimate of the cost. A project whose documents must stay with the team only offers models on own computers. For "Look for new types", the person can write what the ontology has to answer.

**Done when**

- A fact that is selected in the graph is marked on the page and in the details, and the other way round.
- Every action also works with the keyboard and in the list view.
- A page with 398 things, as in the STULZ set, can be used. At most 40 circles are visible at the same time.
- After a new reading, each correction is in the graph or in the list of decisions.
- Two people who edit the same fact do not overwrite each other.

### 4.4 Ontology

**Purpose.** The team sees the types and relations, the questions that they have to answer and how the ontology has changed.

**Parts**

- Project questions with their test result. A click shows the path in the graph that answers the question.
- Graph of the types. Agreed types have a solid line, and proposed types have a dashed line.
- Details of a type with the definition, the attributes, the examples and the types that it is confused with.
- Versions on a line in time. A person can choose two versions and see what is new, changed or removed.

**Actions**

- Add, change and remove a type or a relation.
- Mark a type as agreed.
- Move a circle. The new position is stored for everyone.
- Change the color or the icon of a type.
- Release a version. The app shows the limits, the corrections without a source and the facts that are held back.
- Download the ontology as a file.

**Done when**

- After a change, the file passes the checks of the concept, or the app says which rule it breaks.
- A version can only be released if it reaches the limits. An owner can release it anyway with a written reason.
- The file and the graph on the screen always show the same types.

### 4.5 Decisions

**Purpose.** All open questions are in one list, and the most important one comes first.

**Parts**

- List of open decisions, sorted by the number of test results that they affect.
- The selected decision with its evidence, the possible answers and "What this changes".
- Comments of the team.
- Log of all decisions with the person, the date and the reason.

**Kinds of decisions**

| Kind | Example |
|---|---|
| Types | Are "Accessory" and "Component" the same type? |
| Subject | Which device is this manual about? |
| Table | Which column has the name of the product? |
| Things without a relation | To which device does this value belong? |
| Correction after a new reading | A corrected fact does not fit clearly any more. |
| Allowed pair | A person has drawn a relation that the ontology does not allow. |

**Actions**

- Choose an answer and save it.
- Decide later, or ask the customer. The question then appears in the workshop.
- Reverse a decision. The log keeps both entries.

**Done when**

- The effect is shown before a decision is saved, and it is the same as the result afterwards.
- Every saved decision is in `decisions.jsonl`.

### 4.6 Runs

**Purpose.** A person sees what the program does now, what it costs and what it has found.

**Parts**

- The six steps Read, Propose, Consolidate, Test, Workshop and Release.
- What is being read now, with the page and the facts that were just found.
- Cost so far and the limit.
- Results of the last finished version for three ways to answer, which are graph and text together, the graph alone and the text alone.
- Limits from section 8 of the concept, with "met" or "missed".
- List of earlier runs. Each one has its own address.
- The process dock is only on this page if another run is active than the open one.

**Actions**

- Pause and resume.
- "Stop and keep results". The run ends at once if it has no worker any more, or if it waits for the open passages after a pause or a stop. A run without a worker offers only this action.
- Delete a run that has ended, after a question. Its results and a version that it drafted are deleted with it.
- Set or raise the cost limit. A new limit counts at once, also while a run works.
- Download the version that a run has drafted.
- "New analysis" with three choices. "Look for new types" drafts a version, "Read the documents" uses the last version, and "Test with questions" follows in U6. A person chooses the documents and the model, and sees who gets the text and roughly what the run costs. For new types, the person also writes what the ontology has to answer.

**Done when**

- A run continues when the person closes the browser.
- A run continues after a restart of the server and does not pay twice for the same page.
- A run stops when it reaches the cost limit, and nothing that was read is lost.
- The page shows the progress at most two seconds late.

### 4.7 Workshop with the customer

**Purpose.** The moderator and the customer decide about one question at a time.

**Parts**

- One question in large text with two or three examples from the documents.
- Up to four answers as large buttons, and "Später".
- "Das ändert sich" with a small picture of the effect.
- Names of the people in the room.
- Tally of decided, open and later questions.
- Last page with a summary and the next steps.

The five kinds of questions are in section 10 of the concept.

**Actions**

- Start with the names of the people present.
- Answer, go back or answer later.
- Write down what the customer calls a thing.
- Show the picture of the ontology or the log.

**Done when**

- No technical name and no test score is visible.
- The page can be read from a distance of three meters on a projector with 1920 by 1080 pixels.
- If the connection is lost, the last answer is saved, and the page says so.
- Each answer is in the log with the people present and the examples that were shown.

### 4.8 Share with the customer

**Purpose.** An owner creates a link to one fixed version.

**Parts**

- Choice of the version.
- End date after 7, 14 or 30 days. The default is 14 days.
- Three switches for examples, quotes and pictures of pages. All three are off at first.
- Preview of what the customer sees, in the size of a phone.
- List of links with the number of visits.

**Actions**

- Create a link and copy it. The app shows the link only once, because the database stores only its hash.
- Close a link. This needs a confirmation.

**Done when**

- A closed or expired link shows a short note and no content.
- Parts that are switched off are not sent to the browser at all.

### 4.9 What the customer opens

**Purpose.** The customer reads the agreed version on any device.

**Parts**

- Title, version, date and "gültig bis".
- One card for each project question with the things that belong to it.
- Picture of the ontology in the language of the customer.
- Definition of each type.

**Done when**

- The page works on a phone with a width of 375 px.
- The page has no form and no button that changes something.
- The page never shows corrections, the people who made them or test results.
- Search engines are told not to list the page.

## 5. Data that the UI needs

A page does not read files or tables itself. It calls the service of a package, and the service checks the role of the person. `ProjectService`, `DocumentService` and `RunService` exist. The others follow with their steps.

| Service | Methods in words | Comes from |
|---|---|---|
| Projects | List, create, delete, members, roles | app |
| Documents | List, upload, state, file, page text, records of a page with their places | `reading` |
| Page graph | Things and relations of a page, one fact with all sources, things with the same name | runic, and `correcting` for the corrections |
| Corrections | Write one of the seven actions, history of a fact, undo | `correcting` |
| Ontology | Types, relations, versions, difference between two versions, check, positions, colors and icons | `ontology` |
| Decisions | Open decisions, effect of an answer, save, log | `consolidating` |
| Runs | Start, pause, resume, stop, progress, cost, limits | worker |
| Questions | Ask, ask with a draft, test questions, results | `testing` and runic |
| Sharing | Create a link, close it, content for a link, visits | app |

All tests use invented data. The folders in `prototype/runs` contain text of customers, so they stay on the machine and are never part of the repository or a build.

### What the core has to deliver

- **The place of each quote on its page.** The marks on the page need it. In the SICK set, only 220 of 609 records have a place today. For the others, the UI looks for the quote in the text of the page. If this fails, the page opens without a mark.
- **The effect of an answer before it is saved.** "What this changes" and the comparison need it.
- **A stable id for each fact.** Links to a fact and corrections need it.
- **Progress in small steps.** The dock needs the page, the number of facts and the cost.

## 6. Technical design

### Basis

The app template is already in the repository. It has sign in, users, roles, the session guard and the database. The versions today are Python 3.14, Reflex 0.12.1, appkit-mantine 1.25.0 with Mantine 9.9.0, appkit-user 2.1.0 and runic 0.8.0.

### Packages

The template expects packages in `components/`. Each package has its own `src` and `tests`.

```text
runewright_app/              starts the app and connects the packages
components/
  runewright-core/           the core from section 12 of the concept
  runewright-ui/src/runewright_ui/
    design/                  colors, sizes, theme, icons, page /design
    kit/                     general components
    texts/                   texts in English and German
  runewright-projects/       projects, members and roles
  runewright-documents/      documents: upload, reading, list and preview
  runewright-models/         models: services, keys, prices and their page
  runewright-runs/           runs: worker, costs, process dock and page
  runewright-.../            one package for each further feature
```

The app has the frame, which is the header, the tabs and the process dock. Each package of a feature has the same parts:

- `backend/` contains tables, rules and functions without Reflex, e.g., how high the bars of a page map are. They are easy to test.
- `state/` contains the Reflex state. It calls the service and holds only what the page shows.
- `components/` contains the parts of the page.
- `pages.py` has a function that adds the page. The app gives it the frame.

A package may use `runewright-ui` and `runewright-projects`, because every feature belongs to a project. `runewright-runs` also uses `runewright-models`, because every run needs a model. Other packages do not import each other. The app connects them, e.g., it tells `runewright-projects` how to count the documents.

### Graph

In mail-archive, Python computes the elements and their places. The JSX file only draws them and reports clicks. Runewright uses the same division.

Cytoscape draws the graph, as in mail-archive. We take over the component from there and keep its version 3.34.2. These parts are new:

- **Circles with icons.** Cytoscape paints on a canvas, so it cannot use the CSS variables or `rx.icon`. The Python model gives it the color values from `tokens.py`, and the Lucide icons as SVG pictures.
- **Drawing a relation.** Our own code in the JSX file handles this. A person chooses the two things one after the other, or drags from one to the other. There is an extra package for this, `cytoscape-edgehandles`, but its last version is from 2021.
- **Dropping one thing on another.** Our own code compares the positions of the circles.
- **Place of the selected circle.** The connecting line needs it after each movement.

A canvas is only one picture for the browser. A person cannot reach the circles with the keyboard, and a screen reader cannot read them. The list view therefore has the same things, relations and actions as the graph. It is built in the same step as the graph and not later.

### Preview of documents

The preview uses the same libraries as mail-archive. It shows PDF, Word, Excel and PowerPoint in the browser and loads nothing from other servers. A PDF is drawn page by page as a picture, and only the pages near the visible one are drawn, so a long document stays fast. The drawing happens in the background (a web worker), so the page still reacts while a large drawing takes its time. A picture that an Office file only links to stays empty. These parts follow with the workbench in U4:

- Marks over the words. The PDF component gives the size and scale of each page, so our own layer can lie above it.
- Selecting words on the page to use them as a source. The PDF component has a function for the selected text and its place.

"As read" shows the evidence records of a page. We draw it ourselves.

mail-archive uses version 2.15.0 of the PDF component, and the newest version is 3.10.0. We begin with 2.15.0, because it is tested there. An update is a separate step.

### Files

mail-archive sends files to the browser through the state, and therefore has a limit for the size of a preview. Runewright uses a REST route in its place:

```text
GET /api/projects/{project_slug}/documents/{document_id}/file
```

Reflex does not protect REST routes by itself. The route therefore needs `RequiredSession` and checks the membership.

The files are in the folder `app.documents.folder`, with the id of the project and the document as their path. A file is read by a separate process without settings and passwords, because a file can be made to attack its reader. The database keeps the state of the reading, so another server continues if one stops.

### Runs

A run can take a long time, so it must not depend on the browser or on the web server. mail-archive has solved this with a table of jobs and a separate worker process. We use the same design:

- The page writes a run into the table, and later what the person wants from it, which is "pause" or "end". The table allows only one active run for each project.
- The worker takes the run and reports every second that it is still alive. If it does not report for 30 seconds, another worker continues.
- After each passage, the worker stores the result and the cost. Each answer of a model is also kept in a file, so a run that goes on does not pay for it again.
- A pause, an end and the cost limit take effect after the passages that are open at this moment. They are paid already, so their results are stored. A run can therefore cost a little more than its limit.
- A person who does not want to wait for these passages stops the run a second time. It ends at once, and the worker drops the open calls.
- The page reads the progress from the table.

The app starts the worker as a separate program (`python -m runewright_app.worker`) and starts it again if it stops. The worker does not load Reflex. If several server processes run, each one has its worker, and the table makes sure that they never take the same run.

### Live updates and people

The app can run with several server processes, so a page cannot rely on the memory of one process. Each open page asks the database every two seconds for changes of the run while one works, and otherwise every 20 seconds. It asks every 20 seconds for changes of the project. It also reports that its user is still here. A person who has not reported for 60 seconds is no longer shown.

A Reflex background task continues when the browser is closed. The task must therefore check whether the browser is still connected, and end if it is not.

Reflex also has a shared state for several people. I do not use it here, because it holds the data in the state and not in the database. We would then have two places with the same data.

### Own components

appkit-mantine has most of the components that we need. These have to be built:

- Graph canvas
- Preview with marks
- Connecting line between the page and the graph
- Page map
- Hexagon for the progress
- Process dock
- Button that copies a text

### Texts

All texts are in two language files, for English and German. The code uses only their keys. A person chooses one of the two languages in the account menu or on the login page, and the app starts in English. The labels of types and relations come from the ontology.

## 7. Security and privacy

The rules in `CLAUDE.md` and `SECURITY.md` apply. These points concern the UI:

- **Membership.** Every event and every REST route checks on the server whether the person is a member and has the right role. If not, the answer is the same as for a project that does not exist.
- **Public page.** Only `/s/*` is added to `public_routes`. This list replaces the default of the library, so the sign in pages must stay in it. The page has its own state with `@public_state`, and this state has no access to other data of the project.
- **Shared link.** The token has at least 32 random bytes. Only its hash is stored, and it never appears in a log. The page forbids the browser to pass its address on to other pages.
- **Fixed content.** Creating a link stores a copy of the content without the hidden parts. A later change in the project does not change what the customer sees.
- **Uploads.** The server checks the size, the type by content and the number of files. File names are never used as a path.
- **HTML documents.** They are shown in a closed frame without scripts and without loading anything from other servers.
- **Text from documents is data.** It is always shown as text and never as HTML of our page.
- **Customer data.** Logs contain ids and never quotes. The example data for tests is invented.
- **No outside servers.** Fonts, icons and the PDF component come from the app.

## 8. Speed

These are goals. We measure them in the named step on a normal laptop with a local server.

| What | Goal | Measured in |
|---|---|---|
| Change of the tab in a project | 0.5 seconds | U2 |
| First page of a PDF file with 20 MB | 2 seconds | U3 |
| Graph and marks after a change of the page | 1 second | U4 |
| Selected fact is marked everywhere | 0.1 seconds | U4 |
| Saved correction is visible | 0.5 seconds | U7 |
| Shared link on a phone | 3 seconds | U9 |

- The page only loads the things of the open page and not the whole graph. The largest graph of the tests has 398 things on one page.
- Selecting and moving happens in the browser. The server only gets the result.
- Lists with more than 100 rows are loaded in parts.

## 9. Build plan

Each step ends with something that a person can use. A step gets its own branch, e.g., `feature/ui-documents`, and is merged only when its list is complete.

| Step | Content | Needs | Phase in the concept |
|---|---|---|---|
| U1 | Design system | nothing | can begin now |
| U2 | Projects and frame | U1 | can begin now |
| U3 | Documents and preview | U2 | can begin now |
| U4 | Workbench for reading | U3 | can begin now |
| U5 | Runs and process dock | U2, `reading` | 2 |
| U6 | Questions | U4, U5, search in runic | 2 |
| U7 | Corrections and joining | U4, `correcting` | 3 |
| U8 | Ontology and decisions | U4, `consolidating`, `testing` | 3 |
| U9 | Workshop and shared link | U8 | 4 |
| U10 | Final checks | all | 4 |

U1 to U3 and U5 are done. The steps U6 to U8 do not depend on each other.

### U1. Design system

**Content.** Package `runewright-ui`, tokens, theme, fonts, general components, page `/design`, language files and the test that finds color values outside the tokens.

**First tests.** The style sheet has the same values as the tokens. All contrasts are reached.

**Done when** the checks in section 14 of the design system pass and a person has compared `/design` with the boards.

### U2. Projects and frame

**Content.** Tables for projects and members with a migration, interface for projects, page Projects, header, tabs and presence. The process dock has the state "Nothing runs". The tool for the browser tests is chosen, and one test opens the page Projects.

**First tests.** A person who is not a member gets no data from any event. A reader cannot invite anybody. The cloud profile needs the confirmation.

**Done when** section 4.1 is complete, and two people see each other in a project.

### U3. Documents and preview

**Content.** Upload, list, page map, preview with "Page" and "As read", REST route for files, and reading in the background.

**First tests.** The file route rejects a request without a session and a request from another project. A program file with the ending `.pdf` is rejected.

**Done when** section 4.2 is complete, except for opening a page in the workbench. This follows in U4.

**Result.** The first page of a PDF file with 20 MB is visible after 0.8 seconds. The goal is 2 seconds.

### U4. Workbench for reading

**Content.** Graph for a page and for the types, list view, details with sources, marks on the page and the connecting line. No editing.

**First tests.** The function that chooses the visible circles gives at most 40 and groups the rest by type. A quote without a place is found in the text of the page.

**Done when** a selected fact is marked in all places, a crowded page of the STULZ set can be used, and the goals in section 8 are measured.

### U5. Runs and process dock

**Content.** Table of jobs, worker process, all states of the dock, page Runs, and dialog "New analysis".

**First tests.** Two workers never take the same job. A stopped worker is replaced. The cost limit stops a run after the current page.

**Done when** section 4.6 is complete, except for the results for three ways to answer, which need the graph and follow in U6. The tests use a program that behaves like the reader and needs no model.

**Still open.** These parts of other pages can now use the runs, but they do not do it yet: the stopped runs in "Waiting for you", and the state and test result on the card of a project.

### U6. Questions

**Content.** Question field, answer with facts and sentences, answer with a draft, comparison of two answers, test questions and the test of all questions.

**First tests.** An answer without a source is marked. A reader cannot start a question.

**Done when** the question from section 3 of the concept can be answered after adding the missing relation, and the result is the same as in the test there.

### U7. Corrections and joining

**Content.** All seven actions, history, undo and redo, comparison of two things, and the note when two people edit the same fact.

**First tests.** Each action writes the entry that section 7 of the concept shows. An undo writes `withdraw`. A second person sees the first correction before saving.

**Done when** the part of section 4.3 about corrections is complete, and the check of phase 3 in the concept is passed.

### U8. Ontology and decisions

**Content.** Editing of types, project questions, versions and their comparison, list of decisions, effect of an answer and the log.

**First tests.** The shown effect is the same as the result after saving. A type that is still used cannot be removed without a decision about its facts.

**Done when** sections 4.4 and 4.5 are complete, and a person has turned a draft into a tested version without editing the file.

### U9. Workshop and shared link

**Content.** Workshop view, log, last page, release, creating and closing a link, and the page of the customer.

**First tests.** A closed link gives no content. Hidden parts are not in the answer of the server. The public state cannot read another project.

**Done when** sections 4.7 to 4.9 are complete, and one workshop was held with colleagues in the role of the customer.

### U10. Final checks

**Content.** Check of the whole app with the keyboard and a screen reader, the checklist in `SECURITY.md`, a test with several server processes, and the user guide in `docs`.

**Done when** no open point of the accessibility and security checks is left, or each remaining point is written down with a reason.

### How to work on a step

1. Write the first tests and see them fail.
2. Build `backend/`, then `state/`, then `components/`.
3. Add new components to `/design`.
4. Run `task test` and `task lint`.
5. Look at the page in the browser with invented data.
6. Compare the page with its board and with the list "Done when".
7. Update the documentation.

## 10. Tests

| Kind | What it checks | Runs |
|---|---|---|
| Functions | Choice of circles, places, texts, effect of a change | with `task test` |
| State | Each event with the right role, the wrong role and without membership | with `task test` |
| Services | Each method with the right role, the wrong role and without membership | with `task test` |
| Routes | Access to files and to the shared link | with `task test` |
| Design | Tokens, contrast, no color values in pages, no outside servers | with `task test` |
| Browser | One path for each screen with the example data | before a merge |
| Accessibility | Automatic check of each page, and by hand with the keyboard | before a merge, by hand in U10 |

- The coverage stays at 80% or more, as in the rest of the project.
- The browser tests use Playwright with pytest (`pytest-playwright`) and the installed Google Chrome. `task test:browser` starts the app as in production, with an empty database in Docker. The CI does not run them yet.
- A test never calls a language model. The answers of the model are stored examples.
- A test that lists all events and routes fails if one of them has no check of the membership. It has a short list of exceptions for the public page.

## 11. Open decisions

| No. | Question | My proposal |
|---|---|---|
| O1 | Do the three roles fit, and may only an owner share and release? | Yes, because these two actions give something to the outside. |
| O2 | How does a customer open the link if the project runs only on your own machines? | Version 1 has shared links only on a server that the customer can reach. For local projects, the content could be saved as one file. |
| O3 | Do Runewright and mail-archive share the preview as a package? | Not now. Both use the same libraries, but Runewright needs marks and its own look. |
| O4 | May a customer comment on the shared link? | Not in version 1. Answers belong in the workshop, where they are logged with the people present. |

## 12. Differences from the concept and the boards

| Topic | Concept or board | This document |
|---|---|---|
| Colors, sizes and fonts | The boards have some weak contrasts. | The app has the values of the boards. The design system names the weak spots. |
| Name, languages and profile of a new project | The boards show only the questions. | A dialog after the fifth question asks for them. |
| Order of the tabs | The boards begin with "Workbench". | "Documents" is first, because a project begins with its documents. |
| Deleting a project | It is not on the boards. | In the dialog "Invite people", only for owners. |
| Subject and end of a document | The board shows only the state. | A button "Confirm the subject" in the row. "Correct the subject", "Read again" and "Delete the document" are in a menu, which is in the row and in the preview. All of this is only for editors and owners. |
| Small pictures of the pages | The board shows five pages. | All pages are there, and the list scrolls. |
| Page in the preview | The board shows one page. | All pages stand one below the other and scroll. |
| Long names of documents | The boards have only short names. | Two lines, and a popover with the whole name. |
| Sheets of an Excel file | They are not on the boards. | One button for each sheet above the table. |
| Many things on a page | The boards show pages with few things. | At most 40 circles, and the rest is grouped. |
| Roles | The boards show only "Invite people". | Three roles for each project. |
| Drawing a relation | The boards use dragging or two clicks. | Also the list view, which works with the keyboard. |
| Size of a type in the graph | The first version of the concept used the number of documents. | The number of things, as on the boards. In a small project, most types occur in all documents. |
| Address of a shared link | The board always shows the address. | The address is shown only once, because the database stores only its hash. |
| Editing in a list | It is not on the boards. | A list view with the same actions. |
| Version to beat | The board shows three bars for three ways to answer. | The card says that this needs the graph. The bars follow in U6. |
| "Test with questions" in "New analysis" | A person can choose it. | It is locked and says why, until U6. |
| Buttons of a finished run in the dock | "See what changed" | "Open run", because the comparison of two versions comes with U8. |
| State "Your turn" of the dock | It counts the open decisions. | It exists only on `/design`, because decisions come with U8. |
| Model of a run | It is not on the boards. | A person chooses it in "New analysis". The dialog says who gets the text. |
| Changing the cost limit | The board shows a button only for a run that has stopped. | A button "Change the limit" is also there while a run works or is paused. |
| Reason why a run stopped | It is only in the dock. | The page Runs also shows it in a hint above the steps. |
| Earlier runs | They are not on the boards. | A table "All runs" at the end of the page. |
| Notes of a draft | They are not on the boards. | A card "To check in this version", e.g., for a question without a path. |
