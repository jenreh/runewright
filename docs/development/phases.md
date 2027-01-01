# Build phases

The [concept](https://github.com/jenreh/runewright/blob/main/spec/runewright-concept.md)
is built in phases. The command line comes first and the app last. Each phase
ends with something that can be used.

| Phase | Content | Commands | State |
|---|---|---|---|
| 1 | Ontology file: format, checks, text and schema for the model, comparison of versions | `ontology` | done |
| 2 | Testing with the small model: model profiles, stored calls, test set, measures, suggestions | `test` | done, tried once on invented documents |
| 3 | Reading prose and tables into evidence records | `new`, `read` | done, without tables in PDF files that have no lines |
| 4 | The subject of each document, the roles of table columns, proposing and consolidating a draft from the project questions | `propose` | done, tried once on invented documents |
| 5 | Corrections by hand, release and export | `correct`, `release`, `export` | done |
| 6 | Drawings and plans | `read` | done for PDF files with text, tried only on invented drawings |
| 7 | The app, as in the [UI spec](https://github.com/jenreh/runewright/blob/main/spec/ui-spec.md) | `serve` | started: design system, projects, the frame of a project, documents and runs |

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
- Phase 7 has the steps U1 to U3 and U5 of the UI spec. Of the five pages of a project,
  Documents and Runs are built. The others say that they are not built yet, and so does
  "Share". The card of a project still shows its questions instead of an ontology, and no
  state or test result. "Waiting for you" is always empty.
- A run of the app drafts a version or reads the documents with it. It measures the
  limits of the concept, but it does not answer the test questions, because this needs the
  graph. The app has no page to change a draft yet, so a person downloads it.
- The app reads a document after the upload. In PDF files it finds only tables with lines.
  It shows PowerPoint files and images, but does not read them. It does not notice bad
  text on a scan.
- Phase 6 does not read scans or images, which need a vision model. It does not
  crop pictures of the regions, read the legend of a drawing in a manual, or
  note a tag that is printed near a room. The starter vocabularies are missing.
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

## First test with a real model

`test` ran with Claude Haiku 5.5 on 11 marked passages of the same documents,
three times each.

| Measure | Result | Limit | Met |
|---|---|---|---|
| Same name, same type | 97.8% | at least 95% | yes |
| Nodes per thing | 1.069 | at most 1.05 | no |
| Allowed relations | 100% | at least 95% | yes |
| Exact quotes | 100% | at least 98% | yes |
| Things of type Other | 4.3% | at most 10% | yes |
| Things without a relation | 31.1% | at most 15% | no |
| "Must" questions with a path | 100% | 100% | yes |
| Marked things found, per passage | 81.4% | at least 90% | no |

Recall was 83.8% for things and 72.5% for relations, precision 90.2% and 92.5%.

- The model often misses that a part belongs to the thing the document is about,
  when the passage does not name that thing. This explains most of the parts
  without a relation.
- "EM-7" and "motor EM-7" become two nodes.
- The ontology has no type for a refrigerant.
- The marks are not beyond doubt. "Water circuit" is missing from them, so it
  counts as a wrong find, and the relation from the pump to its base frame is
  debatable.

The set is small and invented, and one person made both the documents and the
marks. The numbers show that the command works, not how good the model is.

Version 0.2.0 of the draft added a type for refrigerants with the relation
`USES`, let `HAS_PART` connect two machines or two parts, and said in its
definition that a component belongs to the machine of the document. The marks
stayed the same.

| Measure | 0.1.0 | 0.2.0 | Limit |
|---|---|---|---|
| Same name, same type | 97.8% | 100% | at least 95% |
| Nodes per thing | 1.069 | 1.000 | at most 1.05 |
| Things of type Other | 4.3% | 1.1% | at most 10% |
| Things without a relation | 31.1% | 5.1% | at most 15% |
| Marked things found, per passage | 81.4% | 81.1% | at least 90% |
| Recall of relations | 72.5% | 90.2% | none |
| Precision of relations | 92.5% | 68.7% | none |

- Precision fell partly because the marks lack true relations, for example the
  refrigerant of the chiller, which had no relation when the marks were made.
- The new definition is too broad. The model now says that a strainer in the
  suction line before the pump is a part of the pump.
- The change was made and measured on the same passages. No half of the test set
  is left to confirm it.

Version 0.3.0 narrowed the definition of `HAS_PART`: what stands beside a
machine, sits in its pipes or ducts, or is used on it is not a part. Both
versions then read 10 passages of two new invented documents, marked before any
model read them.

| Measure, new passages | 0.2.0 | 0.3.0 | Limit |
|---|---|---|---|
| Marked things found, per passage | 87.5% | 78.3% | at least 90% |
| Recall of relations | 91.3% | 85.5% | none |
| Precision of relations | 94.0% | 100% | none |

All other limits were met by both. On the earlier passages, the precision of
relations rose from 68.7% to 74.1%, and the things found fell from 81.1% to
72.3%.

- The false parts are gone, the strainer and the fire damper among them.
- The model now often leaves such items out altogether, although they are things.
  So 0.3.0 is not better, it trades missing items for wrong facts.
- Ten passages are few. One item more or less moves a number by several points.

Version 0.4.0 added one sentence: such an item is still a thing, so list it
without the relation. All three versions then read 10 passages of two further
invented documents, again marked before any model read them.

| Measure, further passages | 0.2.0 | 0.3.0 | 0.4.0 | Limit |
|---|---|---|---|---|
| Marked things found, per passage | 73.7% | 68.8% | 78.8% | at least 90% |
| Precision of things | 95.2% | 100% | 75.0% | none |
| Things of type Other | 3.6% | 0% | 25.0% | at most 10% |
| Recall of relations | 92.6% | 96.3% | 94.4% | none |
| Precision of relations | 84.7% | 96.3% | 94.4% | none |

- 0.4.0 is worse. The model lists almost everything as `Other`, such as ladders,
  pipes and the names of manufacturers.
- A valve, a tank or a damper next to a machine fits neither `Machine` nor
  `Part` as they are defined. This gap is a likely reason why such items are
  missed or become `Other`. It has not been tested.
- Of the three, 0.3.0 has the fewest wrong facts.
