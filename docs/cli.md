# Command line

The command `runewright` creates projects, reads documents, proposes a draft
ontology, checks, compares and tests ontology files, stores corrections and
writes releases. It is the package
`runewright-cli`, which calls `runewright-core`. It needs no database and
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
| PDF | Text, page numbers, [tables with lines and figures](#tables-and-figures-in-pdf-files). **Tables without lines are read as text.** |

A document is named after its file. Where two files have the same name, the
name includes as many folders as it takes to tell them apart.

Passages are cut along headings and at the end of a page. A table is one record with all rows and a
profile of each column: type, samples, share of different and empty values,
units, and other columns with the same values. The model sees only the header
and nine rows.

Not read by default: PowerPoint, images, scanned pages, pictures and text boxes
in Word files, and in PDF files the headings and the tables without lines. Some of
these are read [with docling](#reading-with-docling).

Each record has a `source_hash`, the SHA-256 of its file. It changes when the
file changes, while the `id` of a passage with the same text stays. A runewright
version from before this field cannot read the new records.

A file that cannot be read is reported, the other files are still read, and the
exit code is 1.

### Tables and figures in PDF files

No model is called. A table is found by the lines or colored areas that divide its
cells, and a figure by its picture or by its slanted and curved lines.

| Record | Content |
|---|---|
| `table` | Rows, caption and place. A cell that goes over several rows or columns repeats its text in each of them. A table that goes on after a page is one record, and `pages` in `data` lists its pages. |
| `figure` | Caption, which can be empty, and place. What a picture shows is not read, and `propose` leaves figures out. |

`bbox` is the place on the page: left, top, right and bottom in points, counted from
the upper left corner.

Known limits:

- A table without lines is read as text.
- A small grid inside a drawing can count as a table.
- A page full of framed boxes can count as one large figure.

### Reading with docling

`--parser docling` reads PDF, Word and PowerPoint files with
[docling](https://github.com/docling-project/docling). It finds headings and
tables without lines in a PDF, and it reads PowerPoint. Install it once:

```bash
uv sync --all-packages --extra docling
```

```bash
uv run runewright read documents --parser docling
```

docling downloads its layout and table models on the first run. After that it
works on this machine, and no file leaves it. It does not read scans here.

- The level of a PDF heading comes from the bookmarks of the file. Without
  bookmarks it comes from the number of the heading.
- Running heads that stand on many pages are kept once, as a note. Tables of
  contents are left out.
- Drawings are read as before.

Converting is slow, so `read` stores each converted document in
`.runewright/documents`. `--cache` names another folder. A file is named there by
a hash of its content and of the docling version, so the next run converts only
new and changed files. Delete the folder to convert all files again. It contains
the text of your documents.

### Drawings and plans

A PDF page with line work, little text and either a drawing number or at least
two room labels is read as a drawing. No model is called, so the text must be in
the PDF. A scan is not read.

| Record | Content |
|---|---|
| `title_block` | Drawing number, revision, title, scale, date, material, building and storey, in English or German |
| `parts_list` | A ruled table with a position column, listed downwards or upwards. The column `Assembly` names what the drawing shows. |
| `room_label` | Number, name and area of each room, with storey and building from the title block |
| `note` | All other text, such as dimensions |

`propose` treats a parts list and the room labels like other tables.

Each value of a title block needs a second source: the file name, such as
`PU-4711_rev_B.pdf`, or a drawing list, which is any table with a column
`Drawing No`. `read` prints a `conflict` where the sources differ and names the
values that no source confirms. The record holds `confirmed`, `conflict` or
`open` in `checked`.

Text is read with pypdfium2. For drawings, `--pdf-library` chooses the library:

| Library | Tables | License |
|---|---|---|
| `pypdfium2` (default) | Built by Runewright from the ruled lines. A line across 80% of the sheet counts as its frame and is ignored. | Apache-2.0 or BSD-3-Clause |
| `pymupdf` | The table finder of PyMuPDF | AGPL-3.0 |

`pymupdf` is the extra `runewright-core[pymupdf]`.

A room number looks like `R-012` or `0.012`. `--room-pattern` takes a regular
expression for plans with another style, and at least one label on a plan needs
an area.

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
| `tables.yaml` | What the columns of each table mean, its `type`, and the type that each referring column points to (`targets`) |
| `support.yaml` | The evidence records behind each type, relation and attribute |

Check `subjects.yaml` and `tables.yaml`, because mistakes there change the draft.
Set `confirmed: true` on an entry that you checked or corrected. The next run
then keeps it and does not ask the model about it.

The steps are fixed, and code checks each answer of the model:

1. Name the subject of each document from its first records.
2. Read each table three times and take the most frequent answer.
3. Read passages in batches of 50, until two batches add nothing new. An item
   without an exact quote is dropped. `--passages 400` reads at most 400, in turn
   from all documents, which helps with a slow local model. In tests with three sets
   of 1,100 to 1,400 passages, 400 were enough to see every type, but one to three of
   the 13 to 21 frequent pairs of types were missing.
4. Draft the types four times, sort all candidates into each draft, and keep the
   draft with the best score. Repair it up to three times. Two types that share
   more than a third of their names, such as a device and its model, lower the
   score and are named in the repair.
5. Choose attributes and keys, then relations and question paths. A draft that
   fails the structure check goes back to the model.

If the questions ask for technical data or amounts, one general type holds them
all, with the attributes `value` and `condition`. A column header that holds a
condition, such as `scan_cycle_time_40_ms`, or a model code makes no attribute
of its own.

The definition of a type for work, such as an activity or a process, gets
fixed sentences with an example. They say that a verb or the section heading can name
the work, and that its name is the noun without the thing that the work is done to.
The model then finds more of the work, but it still overlooks a part. Two more types
get fixed sentences:

- The main type is the type of the thing that one document describes. The section
  heading alone can name such a thing, and what a passage names usually belongs to it,
  even if the sentence does not repeat its name.
- The type that holds the values names a value without its owner, so "weight" and not
  "weight of the oven".

Each type should have a relation directly with the main type, because most passages
name a thing next to the subject of the document only. A pair of types that the
documents relate often needs a relation too. Often means at least 3% of all relations
that the model found in the documents, or at least 20% of the relations of one of the
two types and at least 10. If only a part of the passages was read, this number is
lower in the same proportion, but never below 3. If something is missing, the draft
goes back to the model, up to three times. A relation that no question path mentions
is left out, unless a type or one of these pairs needs it.

At the end, the model answers three times whether each document describes one thing of
the main type, several alike or several different ones. `many` in `subjects.yaml` is
true only for several different ones, such as a price list. A manual for two models
has one subject.

A request that gets no answer within 120 seconds is sent three times. Stored
answers are not asked again, so a run that stopped continues where it ended.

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
| `--runs` | Runs of the test, 3 by default. The measures are taken over all runs. |
| `--readings` | Readings of each passage that one run joins, 2 by default. One reading misses many things, so each further one asks the model for what it missed. runic does the same, by default also twice. If you change `--readings`, set `gleaning_passes` in runic to one less, or the graph gets other results than the test shows. |
| `--half` | `improve` (default) or `confirm`. Use `confirm` only to check an improvement. |
| `--report` | Writes the result as JSON |
| `--baseline` | An earlier report, made with the same `--readings`. The test fails if recall or precision fell by more than 2 points. |
| `--cache` | Folder of the stored answers, `.runewright/cache` by default |

The exit code is 1 if a limit is missed, a reading failed or an input is wrong.

A cloud model receives the text of the passages. The local profile only accepts
addresses of this machine and of the hosts in `RUNEWRIGHT_LOCAL_MODEL_HOSTS`,
so the text cannot reach a hosted model by mistake.

The server must support structured output (`response_format` with a JSON schema),
as Ollama does. Without it, small models leave out required fields. Leave
thinking on: without it, Gemma 4 26B skipped most relations in our tests. It then
needs one to two minutes for each passage on a Mac with 24 GB of memory, so Runewright
waits up to 30 minutes for an answer. Set the context length of the
server to at least 16,384 tokens, because Ollama starts with 4,096 on a machine with
24 GB of memory and longer requests are then cut.

Each answer is stored, so a test that stopped continues where it ended. The
stored answers and the report contain text from the documents.

To try the command without a model, add `--model test`. The answers are then
made up, so the measures say nothing about the ontology.

The command does not yet ask the test questions of the ontology. That needs the
graph search of runic, which Runewright does not use yet.

## Corrections

A person who finds a missing or wrong fact stores a correction. `correct` adds
one line to `corrections.jsonl` in the format of runic, which applies the lines
to the graph after each reading. Nobody edits or deletes a line.

```bash
uv run runewright correct add "Machine:P-101 -STANDS_IN-> Room:R-012" --by user-07 --quote "P-101 stands in R-012"
```

A thing is written `Type:name`, or `Type:name @ owner` for a name that is only
unique inside its owner. A relation is written `thing -RELATION-> thing`. The
ontology must have the types, the relation, the pair and the attributes.

| Command | When a person uses it |
|---|---|
| `correct add FACT` | A thing or a relation is missing |
| `correct change OLD NEW` | A name, a type, a value or one end of a relation is wrong |
| `correct remove FACT` | The fact is wrong |
| `correct confirm FACT` | The fact is right |
| `correct merge STAYS OTHER` | Two things are the same. The first one stays. |
| `correct keep-apart ONE OTHER` | Two things share a name, but they are different |
| `correct withdraw ID` | An earlier entry was wrong |
| `correct list` | Shows all entries |

- `--by` is an id such as `user-07`. Do not use a name, because the file goes
  into releases.
- `--set name=value` adds an attribute value to `add`, `change` and `confirm`.
- `--quote` names the words of the document. Runewright finds them in
  `evidence.jsonl`; `--document` and `--page` choose between several places. A
  fact without a quote is allowed, and the release counts it.
- A fact that has a correction already is refused and the earlier entry is
  shown. `--again` stores the new one anyway. Things that are kept apart can only
  be joined after that entry is withdrawn.

## Releases

```bash
uv run runewright release 1.0.0 --report report.json
```

`release` writes `releases/1.0.0` with the ontology file under this version, the
table mappings in the format of runic, the corrections and `release.yaml`. A
version is written once. The working files do not change.

A release needs a report of `test --report` for the same content of the
ontology, with every limit met. `--anyway "reason"` releases without it and
stores the reason. An error in the structure stops the release in every case.
Before the folder appears, runic's own loaders read the files.

The command lists the corrections without a source, the types and relations that
are still `proposed`, and everything in the tables that it left out. A table is
released only if its mapping has `confirmed: true` and it comes from a CSV or
Excel file, because runic reads only those. Records that an older version of
`read` wrote do not say where a table stands, so run `read` again first.

## Export

```bash
uv run runewright export runic --out ../graph/ontology
```

This copies `ontology.yaml`, `tables.yaml` and `corrections.jsonl` of the newest
release, or of the one named by `--release`. `--force` replaces files that are
there already.
