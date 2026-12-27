# Build phases

The [concept](https://github.com/jenreh/runewright/blob/main/spec/runewright-concept.md)
is built in phases. The command line comes first and the app last. Each phase
ends with something that can be used.

| Phase | Content | Commands | State |
|---|---|---|---|
| 1 | Ontology file: format, checks, text and schema for the model, comparison of versions | `ontology` | done |
| 2 | Testing with the small model: model profiles, stored calls, test set, measures, suggestions | `test` | done, not yet run with a real model |
| 3 | Reading prose and tables into evidence records | `new`, `read` | done, without tables in PDF files |
| 4 | The subject of each document, the roles of table columns, proposing and consolidating a draft from the project questions | `propose` | done, tried once on invented documents |
| 5 | Corrections by hand, release and export | `correct`, `release`, `export` | done |
| 6 | Drawings and plans | `read` | open |
| 7 | The app, as in the [UI spec](https://github.com/jenreh/runewright/blob/main/spec/ui-spec.md) | `serve` | open |

Some points are not covered by the finished phases:

- Answering test questions from a temporary graph, comparing it with a text
  search, and the migration after a change, need the changes of runic in section 11
  of the concept. runic 0.9.1 has them, but Runewright does not build a graph yet.
- Phase 0 of the concept checks the models with documents of a customer. It
  needs these documents and is not code.
- Phase 4 does not yet do these steps of the concept: choose one language per
  document, compare two doubtful types directly, replace rare properties by one
  general type, pair text boxes, and keep records of the test set out of the
  proposal. Corrections that the model proposes for gaps in the filled graph
  need the graph and follow with it.
- The log of the decisions in a workshop (`decisions.jsonl`) comes with the app
  in phase 7. Until then, a person sets the `status` in the ontology file.
- runic finds corrected facts again and applies them. Runewright only writes and
  checks the entries, so it does not show the list "To decide".

## First run with a real model

`propose` ran with Claude Haiku 5.5 on four invented documents about a cooling
plant: two manuals, an equipment list and a room list. The draft had 7 types and
6 relations, and each of the 4 questions had a path. A run took one to two
minutes.

The first run showed faults that tests with a fake model had not found. They are
fixed: the model wrote the text of a question where its id was expected, fields
with free keys came back empty, the question about shared names did not show the
names, and an attribute appeared that no table had.

Weaknesses that remain:

- Attributes come from table columns only. A value that only the text states, such
  as a maintenance interval, gets no attribute.
- The draft has a path from a building over a machine to its room, and no relation
  from a building to a room. A person has to correct this.
- One small set of invented documents says little about real documents. Phase 0
  of the concept is still needed.
