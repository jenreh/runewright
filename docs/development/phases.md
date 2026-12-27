# Build phases

The [concept](https://github.com/jenreh/runewright/blob/main/spec/runewright-concept.md)
is built in phases. The command line comes first and the app last. Each phase
ends with something that can be used.

| Phase | Content | Commands | State |
|---|---|---|---|
| 1 | Ontology file: format, checks, text and schema for the model, comparison of versions | `ontology` | done |
| 2 | Testing with the small model: model profiles, stored calls, test set, measures, suggestions | `test` | done, not yet run with a real model |
| 3 | Reading prose and tables into evidence records | `new`, `read` | done, without tables in PDF files |
| 4 | The subject of each document, the roles of table columns, proposing and consolidating a draft from the project questions | `propose` | done, not yet run with a real model |
| 5 | Corrections by hand, decisions, release and export | `release`, `export` | open |
| 6 | Drawings and plans | `read` | open |
| 7 | The app, as in the [UI spec](https://github.com/jenreh/runewright/blob/main/spec/ui-spec.md) | `serve` | open |

Some points are not covered by the finished phases:

- Answering test questions from a temporary graph, comparing it with a text
  search, and the migration after a change, need the changes of runic in section 11
  of the concept. They are in runic 0.9.0, which is not on PyPI yet.
- Phase 0 of the concept checks the models with documents of a customer. It
  needs these documents and is not code.
- Phase 4 does not yet do these steps of the concept: choose one language per
  document, compare two doubtful types directly, replace rare properties by one
  general type, pair text boxes, and keep records of the test set out of the
  proposal. Corrections that the model proposes for gaps in the filled graph
  need the graph and follow with it.
