<div align="center">

# runewright

  **A reflex.dev / AppKit web application.**

  ![Version](https://img.shields.io/badge/version-0.0.1-blue)
  [![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE.md)
  [![Python](https://img.shields.io/badge/python-3.14%2B-orange)](https://www.python.org)
  [![Reflex](https://img.shields.io/badge/reflex-0.12.1-purple)](https://reflex.dev)

  [Getting Started](#project-initialization) • [Branching](#branching)

</div>

---

## Project Initialization

Before initializing the project, install these required tools:

1. `uv`: [installation instructions](https://docs.astral.sh/uv/getting-started/installation/)
2. `task`: [installation instructions](https://taskfile.dev/installation/)

After both tools are installed, run:

```sh
task init
```

This installs the required Python version, syncs dependencies, and installs the pre-commit hooks.

## Command line

`runewright` reads documents, proposes a draft ontology, checks, compares and
tests ontology files, stores corrections and writes releases:

```sh
uv run runewright ontology check examples/pump-station.ontology.yaml
```

See [the command line](docs/cli.md) and the [build phases](docs/development/phases.md).

## In appkit-host

Runewright runs alone with `task run`, and it is also a plugin of
[appkit-host](https://github.com/jenreh/appkit-host), which serves several apps with one
login. See [Deployment](docs/operations/deployment.md#in-appkit-host).

## Tasks

Run `task` to list all commands. `Taskfile.dist.yml` only includes the files in
`taskfiles/`, where the tasks live. `task test` and `task lint` check the whole project,
including the packages in `components/`. `task test:browser` tests the app in Chrome and
needs Docker.

Some taskfiles can be included more than once, each time under another name and with
other variables. This way a second component, image or environment needs no copied tasks:

| File in `taskfiles/` | Set for each include | Use it for |
| --- | --- | --- |
| `Taskfile.qa.yml` | `COMPONENT_DIR`: a folder with `src/` and `tests/` | test, lint, format and type check one component |
| `Taskfile.docker.yml` | `IMAGE_NAME`, and `dir`: the folder with the `Dockerfile` | build and run another image |
| `Taskfile.terraform.yaml` | `ENVIRONMENT` and `TF_DIR` | deploy another environment, with the values from `<ENVIRONMENT>.auto.tfvars` in `TF_DIR` |

`Taskfile.dist.yml` has a commented example for each of them. Two of them look like this:

```yaml
  my-component:
    taskfile: ./taskfiles/Taskfile.qa.yml
    vars:
      COMPONENT_DIR: components/my-component
  api:
    taskfile: ./taskfiles/Taskfile.docker.yml
    dir: ./services/api
    vars:
      IMAGE_NAME: api-image
```

Then `task my-component:test` tests only this component, and `task api:build` builds the
image from `services/api/Dockerfile`. Include the other taskfiles only once. They have no
variables for a second target.

## Documentation

The documentation is plain Markdown in `docs/`, shown as a website by
[pypress](https://github.com/jenreh/pypress). `docs/pypress.json` sets the
navigation and `docs/custom.css` the styling.

```bash
task docs:serve   # preview with live reload
task docs:build   # static website in site/
```

## Commits and releases

Commits follow [Conventional Commits](https://www.conventionalcommits.org):
`<type>(<scope>): <summary>`. Mark a breaking change with `!` and add a
`BREAKING CHANGE: <what breaks>` footer. A `commit-msg` hook and the CI job
`Conventional Commits` check this.

```sh
task release:suggest   # next version and release notes
task release:build     # suggests the version and asks
task release:build -- minor
```

`release:build` bumps the version, commits, pushes and creates the GitHub release
`v<version>` with notes from the commits. The first release uses the version in
`pyproject.toml`. After it, `fix` raises the patch version, `feat` the minor version
and a breaking change the major version (the minor version before 1.0.0).
`cliff.toml` holds these rules.

## Security

See [SECURITY.md](SECURITY.md) for the secure defaults and the checklist to go through
before a deployment.

## Branching

See [BRANCHING.md](BRANCHING.md) for the repository branch naming policy.
