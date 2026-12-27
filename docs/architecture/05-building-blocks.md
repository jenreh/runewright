---
type: building-blocks
sources: [app, components/runewright-ui, prototype, probes, examples, configuration, alembic]
---

# Building blocks

The repository has two parts that do not depend on each other. The web app is the beginning of the product. The research part contains the scripts and ontology files of the tests.

![The web app uses runewright-ui and appkit-user. The research scripts read the example ontologies and load graphs with runic. The planned package runewright-core will replace the scripts.](../diagrams/building-blocks.svg)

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
