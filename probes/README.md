# Probes

These scripts produced the numbers in section 3 of the [concept](../spec/runewright-concept.md). They were run on 25 and 26 December 2026 with runic 0.8.0, Haiku 5.5 and Python 3.14. All texts and tables are invented, except for `runic_retrieval.py`, which uses the stored records of the three document sets.

| Script | Question | Model calls |
| --- | --- | --- |
| `small_model.py` | How consistently does Haiku apply an ontology with four different prompts? | 120, about $0.07 |
| `table_profile.py` | Can Haiku describe a large table from its column profiles? | 9, about $0.01 |
| `runic_today.py` | What does runic do with a designed ontology today? | none |
| `runic_retrieval.py` | How many of the 181 test questions does the search of runic find, and how many with the changes R14 and R15? | none |
| `runic_changes.py` | Do the database statements in section 11 of the concept work on FalkorDB? | none |
| `runic_extraction.py` | Does the new extraction inside runic apply an ontology as well as the best prompt of the first test? | 30, about $0.03 |
| `compile_ontology.py` | Module that checks the ontology file and compiles it for the model and for runic | none |

`runic_extraction.py` needs the branch `feature/rag-ontology-graph` of runic. The scripts with model calls use the signed-in `claude` command. Each script lists its command at the top. `RUNIC` is the path of a runic checkout, which the scripts only read.

Results of `small_model.py`, for three runs per prompt:

| Prompt | Same type, of 35 | Nodes for 10 things | Relation names | Relations, allowed |
| --- | --- | --- | --- | --- |
| Names only | 34, 33, 34 | 11, 12, 11 | 24, 23, 21 | 38, 36, 33, no list |
| Definitions and closed relations | 33, 33, 33 | 11, 11, 11 | 6, 6, 6 | 22 of 24, 22 of 23, 20 of 22 |
| Overlapping types merged | 35, 35, 35 | 10, 10, 10 | 6, 6, 6 | 22 of 22, 24 of 24, 22 of 22 |
| Compiled example file | 35, 35, 35 | 10, 10, 10 | 6, 6, 6 | 22 of 22, 22 of 22, 22 of 22 |

Results of `runic_extraction.py`, for three runs. The texts and the ontology are those of the last row above:

| Same type, of 35 | Relation names | Relations, allowed | Exact quotes | Gaps in the graph |
| --- | --- | --- | --- | --- |
| 35, 35, 35 | 6, 6, 6 | 22 of 22, 21 of 21, 21 of 21 | all | none |

## Search in runic 0.8.0

`runic_retrieval.py` needs the run folders of the prototype, so it works only on a machine that has them. The three calls can run at the same time and take less than a minute:

```bash
cd prototype
.venv/bin/python ../probes/runic_retrieval.py runs/sick ../examples/sick-manuals.ontology.yaml
.venv/bin/python ../probes/runic_retrieval.py runs/majorel ../examples/majorel-policies.ontology.yaml
.venv/bin/python ../probes/runic_retrieval.py runs/stulz ../examples/stulz-climate.ontology.yaml
.venv/bin/python ../probes/runic_changes.py
```

These are the results. A question counts as found if the returned passages contain the expected answer.

| Search, 30 passages | SICK, of 67 | Majorel, of 64 | STULZ, of 50 | All, of 181 |
| --- | --- | --- | --- | --- |
| Present full text search of runic | 1 | 0 | 0 | 1 |
| Passages of the found things, present order | 34 | 32 | 31 | 97 |
| Passages of the found things, sorted by fit | 39 | 46 | 33 | 118 |
| Passages, any word | 15 | 13 | 11 | 39 |
| Passages, any word, sorted by score | 30 | 23 | 24 | 77 |
| Passages, German index, sorted by score | 43 | 37 | 33 | 113 |
| Best 50 sorted again with BM25 | 45 | 41 | 35 | 121 |
| Best 200 sorted again with BM25 | 53 | 49 | 45 | 147 |
| The same as a retriever inside the unchanged runic | 53 | 49 | 45 | 147 |
| Passages of both searches, joined by rank | 47 | 49 | 44 | 140 |
| Word search of the prototype | 50 | 50 | 45 | 145 |

The class `PassageRetriever` in this script can be copied into a project that uses runic 0.8.0. Its list of stop words is German.
