# Prototype

This prototype runs the steps of the [concept](../spec/runewright-concept.md) on PDF and Word files. It produced three separate ontologies:

- [`sick-manuals.ontology.yaml`](../examples/sick-manuals.ontology.yaml) from five product manuals
- [`majorel-policies.ontology.yaml`](../examples/majorel-policies.ontology.yaml) from 16 policies
- [`stulz-climate.ontology.yaml`](../examples/stulz-climate.ontology.yaml) from two manuals for air conditioning

It is research code, so it has no tests and no user interface. The product needs new code.

## Steps

| Step | Script | What it does | Model |
|---|---|---|---|
| Read | `read.py`, `read_word.py` | Turns PDF or Word files into records for passages, tables and figures | no |
| Describe | `profile.py` | Proposes the words that the prompts use for these documents, e.g. "policy" or "product" | yes |
| Propose | `propose.py` | Names things and relations in the records, with exact quotes | yes |
| Consolidate | `consolidate.py` | Drafts types from the project questions and scores four drafts | yes |
| Draft | `draft.py` | Repairs the types, adds attributes, relations and question paths, and checks the structure | yes |
| Refine | `refine.py` | Proposes corrections for the gaps in the filled graph. Code keeps only valid ones | yes |
| Decide | `decide.py` | Applies logged decisions to the draft | no |
| Extract | `extract.py` | Applies the ontology to all records or to a test set | yes |
| Measure | `measure.py` | Compares the extraction with the limits of the concept | no |
| Load and answer | `load.py` | Loads the graph into runic with an embedded FalkorDB and answers the test questions | for the answers |
| Lists and counts | `lists.py` | Answers questions for complete lists and counts from the graph, and compares this with the text search and the full text | yes |
| Find gaps | `gaps.py` | Lists things without a relation and values without an attribute | no |
| Compare in pairs | `pairwise.py` | The first design for merging terms, kept as evidence that it failed | yes |
| Sample | `sample.py` | Prints random facts with their source text for a check by a person | no |
| Ask runic | `run_runic.py` | Loads a set into the new runic and asks all questions or lists there | yes |
| Compare contexts | `measure_context.py`, `measure_answers.py` | Compares the length of passages, the search and the text around a hit | only the second |

`project.py` and `llm.py` are shared by all steps. Each project has a folder in `projects`:

- `project.yaml` holds the profile, the project questions and corrected subjects of single documents. The key `several` names documents that describe many products. Tables with more than five model names in the header switch this on without the key.
- `questions.yaml` holds the test questions with patterns for the correct answer. There are 67 for the SICK manuals, 64 for the policies and 50 for the STULZ manuals. Sets 9 and 10 need several documents.
- `lists.yaml` holds 12 questions for each project that need a complete list or a count, with a pattern for every expected thing.
- `marked.yaml` holds the marked passages.

Claude wrote these files and stood in for the team and the customer, so a domain expert should check them.

## How to run it

You need Python 3.14 and the signed-in `claude` command.

```bash
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -r requirements.txt
./check.sh sick
./check.sh majorel
./check.sh stulz
```

`check.sh` repeats the extraction, the questions, the search for gaps, the list questions and the measures. It uses the stored answers in `runs/cache`, so it takes less than a minute and costs nothing if nothing has changed. You can check all three projects at the same time. The folder `runs` is not meant for version control, because it contains the text of the documents. `runs/earlier` holds the results of the older SICK versions. `check.sh` leaves out sets 9 and 10. To ask them, add the sets to the command, e.g. `python load.py runs/sick ../examples/sick-manuals.ontology.yaml 9,10`.

These are the single steps from the documents to the graph. `python` stands for `.venv/bin/python`. The name of the run folder begins with the name of the project, e.g. `runs/majorel.new` belongs to `projects/majorel`.

```bash
export RUNEWRIGHT_CACHE=runs/cache
python -I read_word.py runs/majorel.new/evidence.jsonl pdf-folder policy-1.docx policy-2.docx
python profile.py runs/majorel.new
python propose.py runs/majorel.new    # add a number, e.g. 220, to read only a sample of long documents
python consolidate.py runs/majorel.new
python draft.py runs/majorel.new runs/majorel.new/draft.yaml
python extract.py runs/majorel.new runs/majorel.new/draft.yaml all 1
python load.py runs/majorel.new runs/majorel.new/draft.yaml 1
python refine.py runs/majorel.new runs/majorel.new/draft.yaml runs/majorel.new/decisions.jsonl
python decide.py runs/majorel.new/draft.yaml runs/majorel.new/decisions.jsonl 0.2.0 runs/majorel.new/ontology.yaml
python extract.py runs/majorel.new runs/majorel.new/ontology.yaml all 1
python load.py runs/majorel.new runs/majorel.new/ontology.yaml
python gaps.py runs/majorel.new runs/majorel.new/ontology.yaml
```

For PDF files, use `python -I read.py runs/sick.new/evidence.jsonl de manual-1.pdf manual-2.pdf`. `read_word.py` needs the same files as PDF for the page numbers. `refine.py` adds to the decisions file, so delete an old one first.

`load.py` answers every question in four ways, which are the path alone, the graph, the text search, and graph and text together.

`lists.py` needs the run folder, the ontology and the groups of questions, e.g. `python lists.py runs/sick ../examples/sick-manuals.ontology.yaml AB`. Run `load.py` first, because it writes the graph file. The way `all` sends the full text of all documents for every question. It costs about 20 cents per question if the answer is not stored yet. The script leaves it out by default if the text has more than 600,000 characters, as for STULZ. The ways `words30` and `words100` are the text search with search words from the model, which is the fair comparison. With `--trace`, the script prints the chosen lines.

For the test sets, replace `all 1` with `fourth 3`, which means the fourth set with three runs, and then call `measure.py` with the run folder and `fourth`. The marked passages of the policies are in the set `final`, and those of the STULZ manuals are in the set `closed`.

Each answer is stored under a hash of the model, the prompt and the number of the run. A second start therefore costs nothing if nothing has changed. One full extraction takes about five minutes with Haiku 5.5. It cost about $0.80 for the SICK manuals, $1.20 for the policies and $1.90 for the STULZ manuals. If the usage limit is reached, the scripts stop. Run the same command again later.

## Run a set through runic

`run_runic.py` needs the branch `feature/rag-ontology-graph` of runic. It uses the stored readings of the small model, so only the questions need new calls:

```bash
export PYTHONPATH=<folder of runic> RUNEWRIGHT_CACHE=runs/cache
python run_runic.py runs/sick ../examples/sick-manuals.ontology.yaml build
python run_runic.py runs/sick ../examples/sick-manuals.ontology.yaml answers
python run_runic.py runs/sick ../examples/sick-manuals.ontology.yaml lists
```

`build` prints the size of the graph, its gaps, what was left out, and whether a second ingestion changes anything. `answers` and `lists` write their results into the run folder. The environment variable `WORKERS` limits the calls at the same time.

The vectors come from a small model of macOS, see `embed/`. A good embedding model should find more.

`generate.py`, `contentgraph.py`, `run_generated.py` and `test_generated.py` were the draft of the generator and of the content layer. runic now has both, so use `python -m runic.rag generate` for new packages. The two scripts that compare contexts still need the draft.

## Limits

- The readers handle PDF and Word files only and do not look at pictures.
- The quality of scanned text is not checked.
- Rows of a damaged table are left out if their columns are not certain. Tables that contain only numbers are not loaded into the graph.
- `load.py` writes typed relations with Cypher, because runic 0.8.0 only writes `RELATES_TO`.
- The text search in `load.py` finds words only and uses no embeddings.
- `extract.py` asks three times for the mapping of each table. The mapping is not stored in a file that a person can edit.
