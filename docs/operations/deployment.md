---
sources: [Dockerfile, docker-compose.yml, start.sh, .github/workflows/04_build_and_publish_docker_image.yml]
---

# Deployment

The app runs as one container and needs a PostgreSQL database. The repository does not describe a server or a cloud environment yet, so this page only covers the container.

## Test the container on your computer

You need Docker and a file `.env.docker`. It must contain `POSTGRES_PASSWORD`, `PROFILES=docker_test`, and the [secrets](configuration.md#secrets) for the database. Then run:

```bash
task docker:test
```

This builds the image and starts the app and a database. The app has the address `http://localhost:8080`, and the database has the port 5433. Other computers cannot reach these ports. Two volumes keep the data: `runewright-postgres19-data` has the database, and `runewright-documents` has the uploaded files.

## What happens at the start

The container runs `start.sh`, which does these steps:

1. It applies the database migrations of the project.
2. It creates the [first administrator](users.md#create-the-first-administrator) if there is no active one.
3. It builds the pages and starts the app on one port.

If a step fails, the container stops, so the app never runs with a database that is only partly migrated. Each start takes a while, because the pages are built at this point.

Docker checks the address `/ping` every 30 seconds. The check has 180 seconds at the start before failures count.

## Get the image of a release

GitHub builds an image for each published release and stores it as `ghcr.io/jenreh/runewright` with the version as its tag. The tag `latest` is the newest release that is not marked as a preview. The [release process](../release/process.md) explains how to publish one.

## Before you go live

Go through the list in [SECURITY.md](https://github.com/jenreh/runewright/blob/main/SECURITY.md#before-you-deploy). These points need work outside the app:

- A proxy in front of the app must handle the encrypted connection. Do not make the port of the app public.
- `FORWARDED_ALLOW_IPS` must contain the addresses of the proxy.
- The folder `/data/documents` needs a volume. It has the files that people upload, and without a volume they are gone when the container is replaced. If several servers run the app, all of them need the same folder.
- The database and this folder need a backup, taken at the same time. The repository contains no script for it.
