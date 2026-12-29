---
type: building-blocks
sources: [app, components/runewright-ui, components/runewright-projects, components/runewright-documents, components/runewright-core, components/runewright-cli, prototype, probes, examples, configuration, alembic]
---

# Building blocks

The repository has three parts. The package `runewright-core` is the product without a user interface, and `runewright-cli` is its command line. The web app is the beginning of the interface, and it reads documents with the core. The research part depends on neither of them. It contains the scripts and ontology files of the tests.

![The web app has one package for each feature, which uses runewright-ui and appkit-user, and it reads documents with runewright-core. The research scripts read the example ontologies and load graphs with runic. The package runewright-core, with the command line in runewright-cli, replaces the scripts step by step.](../diagrams/building-blocks.svg)

## Key modules
<!-- section: modules -->

### Web app

| Path | Content |
|---|---|
| `app/app.py` | Creates the app. It adds the pages for signing in, sets the theme, and adds the check of the session and the security headers. |
| `app/pages/` | Connects the pages with their addresses: projects, profile, sign in, user administration and `/design` |
| `app/components/templates.py` | Layout for pages without a session |
| `app/components/frame.py` | Layout for pages with a session: header, tabs and process dock |
| `app/roles.py` | List of the roles that an administrator can give to a user |
| `app/bootstrap_admin.py` | Creates the [first administrator](../operations/users.md#create-the-first-administrator) |
| `components/runewright-ui` | Design system, general components, and texts in English and German |
| `components/runewright-projects` | Projects, their members and roles, and the page with all projects |
| `components/runewright-documents` | Documents of a project: upload, reading, list and preview, and the route `GET /api/projects/{slug}/documents/{id}/file` |
| `configuration/` | Settings for each [profile](../operations/configuration.md#profiles) |
| `alembic/` | Database migrations of the project, for the tables `projects`, `project_members`, `documents` and `document_records` |

The uploaded files are not in the database. They are in the folder of the setting [`app.documents.folder`](../operations/configuration.md#settings-that-you-may-want-to-change).

The app uses these libraries:

- `appkit-user` has the pages and tables for users, sessions and passwords.
- `appkit-mantine` has the buttons, fields, tables and other components.
- `appkit-commons` reads the configuration and opens the database.

`runic` is already a dependency of the project, but the app does not use it yet.

### Core

| Path | Content |
|---|---|
| `components/runewright-core/src/runewright/ontology/` | The [ontology file](../cli.md): format, checks, output format for the model, comparison of versions |
| `components/runewright-core/src/runewright/project/` | Name, profile and languages of a [project](../cli.md#projects) |
| `components/runewright-core/src/runewright/reading/` | [Readers](../cli.md#reading-documents) for documents, passages and table profiles |
| `components/runewright-core/src/runewright/proposing/` | Candidates, drafts, scores and checks for a [proposal](../cli.md#proposing-a-draft) |
| `components/runewright-core/src/runewright/correcting/` | [Corrections](../cli.md#corrections) by hand |
| `components/runewright-core/src/runewright/exporting/` | [Releases](../cli.md#releases) and the export for runic |
| `components/runewright-core/src/runewright/evidence/` | Records of the regions of documents that a model reads |
| `components/runewright-core/src/runewright/models/` | [Model profiles](../cli.md#testing-with-a-model), calls with checked answers, stored answers |
| `components/runewright-core/src/runewright/testing/` | Test set, reading of passages, measures and suggestions |
| `components/runewright-cli` | The [command line](../cli.md) |

The checks, the output format, the prompt and the rules for what is written follow runic. Keep them equal, so that a test
says something about what runs later.

### Research

| Path | Content |
|---|---|
| `prototype/` | Reads documents, drafts an ontology, tests it, and loads the result into runic. See the [README of the prototype](https://github.com/jenreh/runewright/blob/main/prototype/README.md). |
| `probes/` | Small tests that answer one question each. `compile_ontology.py` checks an ontology file. See the [README of the probes](https://github.com/jenreh/runewright/blob/main/probes/README.md). |
| `examples/` | Ontology files, and in `examples/generated` the packages that runic generated from them |

The scripts have no automatic tests in the CI. Do not import them into the app.

## Rules for new code

- A new package goes to `components/` and has its own `src` and `tests`. `task test` and `task lint` include it.
- A feature of the interface gets its own package with `backend/`, `state/`, `components/` and `pages.py`. It may use `runewright-ui` and `runewright-projects`, but no other feature. `app/app.py` connects them. The [UI spec](https://github.com/jenreh/runewright/blob/main/spec/ui-spec.md#packages) describes the parts.
- A page that needs a session uses `authenticated_page`. An event or route that reads protected data also checks the rights on the server. The services `ProjectService` and `DocumentService` check the role in the project themselves, so a page cannot forget it.
