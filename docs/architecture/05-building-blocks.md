---
type: building-blocks
sources: [app, components/runewright-ui, components/runewright-core, components/runewright-cli, prototype, probes, examples, configuration, alembic]
---

# Building blocks

The repository has three parts that do not depend on each other. The package `runewright-core` is the product without a user interface, and `runewright-cli` is its command line. The web app is the beginning of the interface. The research part contains the scripts and ontology files of the tests.

![The web app uses runewright-ui and appkit-user. The research scripts read the example ontologies and load graphs with runic. The package runewright-core, with the command line in runewright-cli, replaces the scripts step by step.](../diagrams/building-blocks.svg)

## Key modules
<!-- section: modules -->

### Web app

| Path | Content |
|---|---|
| `app/app.py` | Creates the app. It adds the pages for signing in, sets the theme, and adds the check of the session and the security headers. |
| `app/pages/` | One file for each page. Today these are the user administration and the page `/design`. |
| `app/components/templates.py` | Layouts for pages with and without a session |
| `app/roles.py` | List of the roles that an administrator can give to a user |
| `app/bootstrap_admin.py` | Creates the [first administrator](../operations/users.md#create-the-first-administrator) |
| `components/runewright-ui` | Design system, general components, and texts in English and German |
| `configuration/` | Settings for each [profile](../operations/configuration.md#profiles) |
| `alembic/` | Database migrations of the project |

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
- A feature of the interface goes to its own folder in `runewright-ui`. A feature never imports another feature. The [UI spec](https://github.com/jenreh/runewright/blob/main/spec/ui-spec.md#packages) shows the planned folders.
- A page that needs a session uses `authenticated_page`. An event or route that reads protected data also checks the rights on the server.
