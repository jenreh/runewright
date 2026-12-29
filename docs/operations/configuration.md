---
sources: [configuration, app/configuration.py, components/runewright-runs/src/runewright_runs/configuration.py, scripts/init_env.py, app/bootstrap_admin.py]
---

# Configuration

The settings are YAML files in `configuration/`. Passwords and keys are never in these files.

## Profiles

The app always reads `config.yaml` first. The environment variable `PROFILES` names the files that are read after it. A value from a later file replaces the value from an earlier one.

| `PROFILES` | File | Use |
|---|---|---|
| `local` | `config.local.yaml` | Your computer. The app uses port 8080 and the server part port 3030. |
| `devcontainer` | `config.devcontainer.yaml` | The dev container. The database has the host name `db`. |
| `docker_test` | `config.docker_test.yaml` | The containers from `docker-compose.yml`. Everything uses port 8080. |
| `prod` | `config.prod.yaml` | Production. The public address comes from a secret, and the database connection must be encrypted. |

## Secrets

A value like `secret:run-db-user` in a YAML file is the name of a secret. The environment variable `SECRET_PROVIDER` says where the app looks for it. The default is `local`, which means environment variables and the file `.env`. The other values are `azure`, `aws_ssm`, `appkit_vault`, `macos` and `windows`.

With `local`, the secret `run-db-user` is the environment variable `RUN_DB_USER`. The other names follow the same rule.

| Secret | Content |
|---|---|
| `run-db-host`, `run-db-name` | Address and name of the PostgreSQL database |
| `run-db-user`, `run-db-password` | Account for the database |
| `run-db-encryption-key` | Key for encrypted columns. `task init` creates one for your computer. |
| `run-server-endpoint` | Public address of the app. Only the profile `prod` needs it. |
| `run-admin-email`, `run-admin-password` | Account of the [first administrator](users.md#create-the-first-administrator) |

The key for the models of Anthropic is not one of these secrets. The library that calls the model reads it from the environment variable `ANTHROPIC_API_KEY`. Without it, the app works, but a run of a project with a cloud model stops at once and names the missing variable.

> [!WARNING]
> Keep a safe copy of `run-db-encryption-key`. Without it, nobody can read the encrypted columns again. Use a different key for each environment.

`task init` also writes `REFLEX_SECRET_KEY` to `.env`, so sessions in the browser stay valid after a restart.

## Settings that you may want to change

| Setting | Value in `config.yaml` | Meaning |
|---|---|---|
| `app.authentication.session_timeout` | 25 | Minutes until a session ends when nobody uses the page |
| `app.authentication.public_routes` | sign-in and password pages | Pages that work without a session. All other pages need one. |
| `app.authentication.login_rate_limit` | 5 attempts in 15 minutes | Limit for wrong passwords. After it, signing in is blocked for 15 minutes. |
| `app.authentication.oauth_providers` | none | Signing in with GitHub or Azure. The file has an example in a comment. |
| `reflex.trusted_proxy_hops` | 0 in `config.prod.yaml` | Number of proxies in front of the app. With a wrong number, all users share one limit for wrong passwords. |
| `app.documents.folder` | `.runewright/documents`, in a container `/data/documents` | Folder for the files that people upload. It must stay when the app is updated. |
| `app.documents.max_megabytes` | 100 | Largest size of one file |
| `app.documents.max_files` | 500 | Most documents in one project |
| `app.runs.folder` | `.runewright/runs`, in a container `/data/runs` | Folder for the answers of the models. If it is lost, a run that goes on pays for its passages again. The answers quote the documents, so protect this folder like the documents. |
| `app.runs.cost_limit` | 5 | Limit of a new run in dollars. An editor can change it for each run. |
| `app.runs.passages_at_once` | 4 | Passages that a run reads at the same time |
| `app.runs.cloud_model` | `anthropic:claude-haiku-5-5` | Model for projects whose customer has agreed to a cloud model |
| `app.runs.starts_worker` | `true` | The app starts the [worker](deployment.md#the-worker). |
| `app.database.ssl_mode` | `require` in `config.prod.yaml` | Use `verify-full` when you have the certificate of the database server. |

### A local model

Projects with a local model can start a run only if these settings are there. The server of the model needs an interface like the one of OpenAI, as Ollama and llama.cpp have it. Use the name that this server gives to the model:

```yaml
app:
  runs:
    local_model: name-of-the-model
    local_url: http://localhost:11434/v1
    passages_at_once: 1
```

The app refuses an address on another computer, because the text of these projects must stay with you. If the model runs on another computer of your own, add its host name to `app.runs.local_hosts`.

Many local servers answer one request after the other. Then a higher value of `passages_at_once` only makes the requests wait.

### Passkeys

Passkeys are on by default. Their domain (`rp_id`) is the host name of `server_url`, or of `frontend_url` if that is set.

A passkey is bound to this domain. If the app moves to another host name, nobody can use the old passkeys. To keep them valid across subdomains, or to allow several addresses, set the values yourself:

```yaml
app:
  authentication:
    passkeys:
      rp_id: example.com
      rp_name: Runewright
      origins:
        - https://app.example.com
```

The app creates the database tables for passkeys when it starts.

Add a route to `public_routes` only if the page must work without a session.
