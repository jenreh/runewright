# Get started

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), [Task](https://taskfile.dev/installation/) and Git.

## Install

```bash
task init
```

## Run the app

The app needs Postgres and a `.env` file. Copy the template, and create two keys:

```bash
cp -n .env.default .env
uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
uv run python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Enter the first key as `run-db-encryption-key` and the second as `REFLEX_SECRET_KEY` in `.env`. The dev container creates its own `.env`, so you can leave out this step there.

Set the database and admin values in the file, create the database, and then run:

```bash
uv run appkit-auth init-db
task db:upgrade
task admin:bootstrap
task run
```

AppKit Auth maintains its own authentication tables and upgrades them when the
app starts. `appkit-auth init-db` prepares them before the administrator is
created. `task db:upgrade` creates the tables of Runewright, e.g., for projects.
Run it again after each update of the code.

Before you can start an analysis, sign in as the administrator and
[add a model](operations/models.md#add-a-model).

If an existing database has an `alembic_version` entry for `appkit_user`,
`appkit_user_1_18`, or `appkit_auth_2_0`, its project migration history must
be reconciled before using project Alembic commands. Back up the database and
check for other project revisions before changing its recorded revision.

## Check your changes

```bash
task test
task lint
```

`task test:browser` starts the app as in production, with an empty database in
Docker, and tests it in Google Chrome. It needs Docker and Chrome, takes about half
a minute, and does not use your `.env` or your database.

## Write documentation

Every Markdown file in `docs/` is a page. Preview the site while you write:

```bash
task docs:serve
```

Add each new page to the sidebar in `docs/pypress.json`. Otherwise it does not show up in the navigation.

`task docs:build` writes a static website to `site/`.
