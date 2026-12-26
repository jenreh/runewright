# Get started

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), [Task](https://taskfile.dev/installation/) and Git.

## Install

```bash
task init
```

## Run the app

The app needs Postgres and a `.env` file. `task init` creates the file. Set the database and admin values in it, create the database, and then run:

```bash
uv run appkit-auth init-db
task admin:bootstrap
task run
```

AppKit Auth maintains its own authentication tables and upgrades them when the
app starts. `appkit-auth init-db` prepares them before the administrator is
created. Project-specific migrations, if any, can be applied with
`task db:upgrade`.

If an existing database has an `alembic_version` entry for `appkit_user`,
`appkit_user_1_18`, or `appkit_auth_2_0`, its project migration history must
be reconciled before using project Alembic commands. Back up the database and
check for other project revisions before changing its recorded revision.

## Check your changes

```bash
task test
task lint
```

## Write documentation

Every Markdown file in `docs/` is a page. Preview the site while you write:

```bash
task docs:serve
```

Add each new page to the sidebar in `docs/pypress.json`. Otherwise it does not show up in the navigation.

`task docs:build` writes a static website to `site/`.
