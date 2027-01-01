---
sources: [Dockerfile, docker-compose.yml, start.sh, runewright_app/plugin.py, runewright_app/worker.py, .github/workflows/04_build_and_publish_docker_image.yml]
---

# Deployment

The app runs as one container and needs a PostgreSQL database. The repository does not describe a server or a cloud environment yet, so this page only covers the container.

## Test the container on your computer

You need Docker and a file `.env.docker`. It must contain `POSTGRES_PASSWORD`, `PROFILES=docker_test`, and the [secrets](configuration.md#secrets) for the database. Then run:

```bash
task docker:test
```

This builds the image and starts the app and a database. The app has the address `http://localhost:8080`, and the database has the port 5433. Other computers cannot reach these ports. Three volumes keep the data: `runewright-postgres19-data` has the database, `runewright-documents` has the uploaded files, and `runewright-runs` has the answers of the models. An administrator adds the [models](models.md) after the first start. If a model has no key of its own, `.env.docker` also needs the variable for its service, e.g., `ANTHROPIC_API_KEY`.

## What happens at the start

The container runs `start.sh`, which does these steps:

1. It creates or upgrades the tables of the login and of Runewright.
2. It creates the [first administrator](users.md#create-the-first-administrator) if there is no active one.
3. It builds the pages and starts the app on one port.

If a step fails, the container stops, so the app never runs with a database that is only partly migrated. Each start takes a while, because the pages are built at this point.

Docker checks the address `/ping` every 30 seconds. The check has 180 seconds at the start before failures count.

## The worker

The app starts a second program, `python -m runewright_app.worker`. It carries out the runs, and the app starts it again if it stops. When the app ends, the worker first waits up to 60 seconds for the answers that are already paid, and then ends too. The next worker continues with the run. A container ends all its programs at once, so the passages that were open at this moment are paid again.

With `reflex.workers: 2`, there are two server processes and also two workers. They share the runs through the database and never take the same one, so two projects can have a run at the same time.

You can also run the worker as a service of its own, e.g., in a second container with the same image and the same settings. Set `app.runs.starts_worker` to `false` for the app then. Both need the same database and the same folders.

If no worker is there, a run waits, and the page says so after 20 seconds. The log of the app has the reason.

## In appkit-host

Runewright is also a plugin of [appkit-host](https://github.com/jenreh/appkit-host), which serves several apps from one server with one login. Its pages are below `/runewright` there.

1. Install the package `runewright` in the host, and run `appkit-host migrate`. It creates the tables in a schema of their own.
2. Give the role `runewright_user` to each person who may open Runewright.
3. If you need other values, add a section `apps.runewright` with `documents` and `runs`, see [Configuration](configuration.md). The folders are in the data folder of the host, e.g., `data/runewright/documents`.

The host has the login, the profile, the user administration, the database and the key for encrypted columns. An administrator of the host sets up the [models](models.md) in Runewright. The host also starts the worker and sends it its settings. A worker as a service of its own only works if Runewright runs alone.

## Get the image of a release

GitHub builds an image for each published release and stores it as `ghcr.io/jenreh/runewright` with the version as its tag. The tag `latest` is the newest release that is not marked as a preview. The [release process](../release/process.md) explains how to publish one.

## Before you go live

Go through the list in [SECURITY.md](https://github.com/jenreh/runewright/blob/main/SECURITY.md#before-you-deploy). These points need work outside the app:

- A proxy in front of the app must handle the encrypted connection. Do not make the port of the app public.
- `FORWARDED_ALLOW_IPS` must contain the addresses of the proxy.
- The folder `/data/documents` needs a volume. It has the files that people upload, and without a volume they are gone when the container is replaced. If several servers run the app, all of them need the same folder.
- The folder `/data/runs` needs a volume too. It has the answers of the models. Without it, a run that goes on pays for its passages again.
- The database and the folder `/data/documents` need a backup, taken at the same time. The repository contains no script for it.
