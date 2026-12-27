# Command line

The command `runewright` checks, compares and tests ontology files. It needs no
database and no `.env`. Only `test` needs a model.

```bash
uv run runewright ontology check examples/pump-station.ontology.yaml
uv run runewright ontology card examples/pump-station.ontology.yaml
uv run runewright ontology schema examples/pump-station.ontology.yaml
uv run runewright ontology diff examples/sick-manuals.draft-0.1.0.yaml examples/sick-manuals.ontology.yaml
```

| Command | What it shows | Exit code 1 |
|---|---|---|
| `check` | The problems of one or more files | A file cannot be loaded or has an error |
| `card` | The text about the ontology that the model reads | The file cannot be loaded |
| `schema` | The JSON schema of the answer that the model must give | The file cannot be loaded |
| `diff` | The changes of types and relations between two versions | A file cannot be loaded |

## File checks

A file must follow the format of runic. Both `runewright/1` and
`runic-ontology/1` are accepted. `check` then reports these problems:

| Problem | Level |
|---|---|
| A type has no relation | error |
| A "must" question has no path | error |
| The hierarchy has more than two levels | error |
| A relation is used by no question path | warning |
| More than 15 types or 20 relations | warning |

## Comparing versions

`diff` matches types and relations by their `id`, so it can tell a renamed item
from a new one. It marks the changes after which the documents must be read
again. It does not compare questions or metadata, and it does not create a
migration yet.

## Testing with a model

`test` lets a model read the marked passages with the ontology and measures what
it found.

```bash
uv run --env-file .env runewright test examples/pump-station.ontology.yaml examples/test-set/pump-station.evidence.jsonl examples/test-set/pump-station.testset.yaml
```

The three files are:

| File | Content |
|---|---|
| Ontology | The file to test |
| Evidence | One JSON record per line with `id`, `document_id`, `kind`, `text` and, if known, `page` and `section` |
| Test set | The `passages` with their `half`, `things` and `relations`, and the `subjects` of the documents. See the [example](https://github.com/jenreh/runewright/blob/main/examples/test-set/pump-station.testset.yaml). |

| Option | Meaning |
|---|---|
| `--profile` | `cloud` (default) or `local` |
| `--model` | Name of the model. The default in the cloud is `anthropic:claude-haiku-5-5`, which needs `ANTHROPIC_API_KEY`. |
| `--base-url` | Address of a local model with an OpenAI-compatible API |
| `--runs` | Readings of each passage, 3 by default |
| `--half` | `improve` (default) or `confirm`. Use `confirm` only to check an improvement. |
| `--report` | Writes the result as JSON |
| `--baseline` | An earlier report. The test fails if recall or precision fell by more than 2 points. |
| `--cache` | Folder of the stored answers, `.runewright/cache` by default |

The exit code is 1 if a limit is missed, a reading failed or an input is wrong.

A cloud model receives the text of the passages. The local profile only accepts
addresses of this machine and of the hosts in `RUNEWRIGHT_LOCAL_MODEL_HOSTS`,
so the text cannot reach a hosted model by mistake.

Each answer is stored, so a test that stopped continues where it ended. The
stored answers and the report contain text from the documents.

To try the command without a model, add `--model test`. The answers are then
made up, so the measures say nothing about the ontology.

The command does not yet ask the test questions of the ontology. That needs the
graph search of runic, which is not released.
