# Command line

The command `runewright` creates projects, reads documents, proposes a draft
ontology, and checks, compares and tests ontology files. It needs no database and
no `.env`. Only `propose` and `test` need a model.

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

## Projects

```bash
uv run runewright new pump-station --profile local --language de
```

This creates the folder `pump-station` with `runewright.yaml` and `documents/`.
The profile is fixed. In this folder, `test` uses it and refuses another one.
The cloud profile needs `--customer-agreed`, because a hosted model then
receives the text of the documents.

## Reading documents

```bash
uv run runewright read documents
```

`read` turns files and folders into records in `evidence.jsonl`. It calls no
model. `--out` names another file, and `--chunk-size` changes the length of a
passage, 1200 characters by default.

| File | What is read |
|---|---|
| Word (`.docx`) | Headings, paragraphs, tables, headers and footers |
| Excel (`.xlsx`), CSV | Each sheet as one table |
| HTML, Markdown, text | Headings, paragraphs and tables |
| PDF | Text and page numbers. **Tables are not recognized.** |

Passages are cut along headings. A table is one record with all rows and a
profile of each column: type, samples, share of different and empty values,
units, and other columns with the same values. The model sees only the header
and nine rows.

Not read yet: PowerPoint, images, scanned pages, pictures and text boxes in Word
files, and headings in PDF files. PDF tables need a reader that either has a
known vulnerability (through Pillow) or has the AGPL license, so none is
included.

A file that cannot be read is reported, the other files are still read, and the
exit code is 1.

## Proposing a draft

Add the questions that the finished graph must answer to `runewright.yaml`:

```yaml
questions:
  - {id: q1, priority: must, text: "Which machines stand in a given room?"}
  - {id: q2, priority: should, text: "Which standards apply to a machine?"}
```

Then, in the project folder:

```bash
uv run runewright read documents
```

```bash
uv run runewright propose
```

`propose` uses the profile of the project and takes `--model`, `--base-url` and
`--cache` like `test`. It writes four files:

| File | Content |
|---|---|
| `ontology.yaml` | The draft. Every type and relation has the status `proposed`. `--out` names another file, and `--force` replaces it. |
| `subjects.yaml` | What each document describes, as the model named it |
| `tables.yaml` | What the columns of each table mean |
| `support.yaml` | The evidence records behind each type, relation and attribute |

Check `subjects.yaml` and `tables.yaml`, because mistakes there change the draft.
Set `confirmed: true` on an entry that you checked or corrected. The next run
then keeps it and does not ask the model about it.

The steps are fixed, and code checks each answer of the model:

1. Name the subject of each document from its first records.
2. Read each table three times and take the most frequent answer.
3. Read passages in batches of 50, until two batches add nothing new. An item
   without an exact quote is dropped.
4. Draft the types four times, sort all candidates into each draft, and keep the
   draft with the best score. Repair it up to three times.
5. Choose attributes and keys, then relations and question paths. A draft that
   fails the structure check goes back to the model.

`propose` prints what a person should look at, for example a type that no
question needs.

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
graph search of runic 0.9.0, which Runewright does not use yet.
