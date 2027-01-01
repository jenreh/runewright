---
type: building-blocks
sources: [runewright_app, components/runewright-ui, components/runewright-projects, components/runewright-documents, components/runewright-models, components/runewright-runs, components/runewright-core, components/runewright-cli, prototype, probes, examples, configuration]
---

# Building blocks

The repository has three parts. The package `runewright-core` is the product without a user interface, and `runewright-cli` is its command line. The web app is the beginning of the interface. It reads documents, drafts an ontology and tests it with the core. The research part depends on neither of them. It contains the scripts and ontology files of the tests.

![The web app starts a worker. Both use one package for each feature, and these packages use runewright-ui, appkit-user and runewright-core. The research scripts read the example ontologies and load graphs with runic. The package runewright-core, with the command line in runewright-cli, replaces the scripts step by step.](../diagrams/building-blocks.svg)

## Key modules
<!-- section: modules -->

### Web app

| Path | Content |
|---|---|
| `runewright_app/plugin.py` | Describes Runewright as an app for [appkit-host](../operations/deployment.md#in-appkit-host): its pages, REST routes, settings, roles and tables |
| `runewright_app/main.py` | Runs the plugin alone. The package `appkit-apps` adds the login, the profile, the user administration, the check of the session and the security headers. |
| `runewright_app/design.py` | How these pages look if Runewright runs alone |
| `runewright_app/pages.py` | All pages of Runewright with their addresses |
| `runewright_app/services.py` | Connects the services with their settings when the server starts, and starts the worker |
| `runewright_app/components/frame.py` | Layout for pages with a session: header, tabs and process dock |
| `runewright_app/worker.py` | The program that carries out the runs. The app starts it as a separate process. |
| `runewright_app/runs.py` | Gives the runs the documents of a project, because the two packages do not know each other |
| `runewright_app/roles.py` | List of the roles that an administrator can give to a user |
| `runewright_app/bootstrap_admin.py` | Creates the [first administrator](../operations/users.md#create-the-first-administrator) |
| `components/runewright-ui` | Design system, general components, and texts in English and German |
| `components/runewright-projects` | Projects, their members and roles, and the page with all projects |
| `components/runewright-documents` | Documents of a project: upload, reading, list and preview, and the route `GET /api/projects/{slug}/documents/{id}/file` |
| `components/runewright-models` | The models that a run can use: their services, keys and prices, and the page [Models](../operations/models.md) for administrators |
| `components/runewright-runs` | Runs of a project: the table of runs, the worker, costs, the process dock, the page Runs and the dialog "New analysis" |
| `configuration/` | Settings for each [profile](../operations/configuration.md#profiles) |
| `runewright_app/migrations/` | Database migrations of the project, for the tables `projects`, `project_members`, `documents`, `document_records`, `language_models`, `runs` and `run_readings` |

The uploaded files and the answers of the models are not in the database. They are in the folders of the settings [`app.documents.folder` and `app.runs.folder`](../operations/configuration.md#settings-that-you-may-want-to-change).

### How a run works

1. A person chooses a model in the dialog "New analysis" and starts the run. `RunService` checks the role and whether the project can use the model, and writes a row into the table `runs`.
2. The worker takes the row and reports every second that it still works on it. If it does not report for 30 seconds, another worker continues with this run.
3. The worker asks `ModelService` for the model of the run with its key. It then asks the model about each passage. It stores every answer, what it has found, and the cost.
4. The page and the process dock read the row every two seconds.

A pause, an end and a new cost limit are written into the same row, and the worker reads them with its next report. The worker does not need the web server for this, so a run continues when the browser is closed. It pays nothing twice, because the answers are stored in files.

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
- A feature of the interface gets its own package with `backend/`, `state/`, `components/` and `pages.py`. It may use `runewright-ui` and `runewright-projects`, but no other feature. `runewright_app/pages.py` and `runewright_app/services.py` connect them. The [UI spec](https://github.com/jenreh/runewright/blob/main/spec/ui-spec.md#packages) describes the parts.
- A page that needs a session uses `authenticated_page`. An event or route that reads protected data also checks the rights on the server. The services `ProjectService`, `DocumentService` and `RunService` check the role in the project themselves, so a page cannot forget it.
