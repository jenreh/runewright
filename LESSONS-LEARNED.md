# Lessons learned

Status: 26 December 2026, after four tests of the [concept](spec/runewright-concept.md). The first test used five SICK manuals. The second test used 16 policies from Majorel and Bertelsmann, and it built the SICK ontology again from the beginning. The third test asked both sets for complete lists and counts. The fourth test used two STULZ manuals for air conditioning, which describe many products and have most facts in tables. After these tests, I checked what runic itself finds for the same questions, and I changed the plan for runic because of the result. The changes are now written in a branch of runic, and I asked all questions again through runic.

Part 1 is for people who build an ontology from documents. Part 2 lists where the concept is weakest, so you can challenge it. Part 3 has the instructions for Claude.

## Part 1. For people who build an ontology

### Before you start

1. **Write the questions first.** The types come from eight project questions. When I tried to build them from the terms in the documents, 67 of 70 terms were left after merging.
2. **Compare with a plain text search from the first day.** In all tests, a word search with 30 passages answered almost as many questions as the graph. If your questions only ask for single facts, you may not need a graph. This was also true for complete lists and counts in the third test.
3. **Write questions that need several documents.** These were much harder than questions about single facts, and they showed errors in the search that no other question had shown.
4. **Test with customer documents early.** My tests with invented texts gave good numbers and hid the largest error in the design. The first manuals showed it within minutes.
5. **Look at the documents before you choose tools.** One manual was a poor scan, and one repeated its text in ten languages. In a Word file, the text boxes were stored in the wrong order, so names stood next to the wrong duty. I only saw this on the rendered page. In a handbook, a table of dots showed which devices fit together, and the reader lost all dots.
6. **Make one ontology per topic.** Devices and policies share almost no types.
7. **Find out whether a document describes one thing or many.** A manual for one device and a handbook for many devices need different instructions for the model. In the handbook, every fact must name its own device.

### While you build the ontology

8. **A valid structure is not enough.** The first SICK draft passed every structure check and answered only 32 of 53 questions on its paths.
9. **Search for gaps in the filled graph.** Look for things without a relation and for values without an attribute. The small model can propose the corrections itself. This raised the SICK draft from 40 to 58 of 67 on its paths, without any decision by a person.
10. **Ask people about the types that only some drafts have.** The small model never proposed the type Prohibition as a correction, although three of its four first drafts had it.
11. **Confirm the subject of every document.** The model was wrong for 3 of 16 policies. Every later step uses this name.
12. **Do not make one attribute per property.** Of 80 measured properties, only one occurred in two manuals. One general type with a value and a condition works better. In the STULZ graph, this type holds about 5,560 of the 9,015 things.
13. **Say where a name is unique.** Terminal Q1 exists in several products. Without this information, the graph mixes them.
14. **Let a person confirm each table mapping.** All six clear errors in the sample of the manuals came from tables that the model had read in the wrong way.
15. **Leave a value out if its column is not certain.** Code once gave several outdoor units a height limit of 10 m, although the page says 15 m or 20 m. A missing value sends the reader to the text. A wrong value looks as good as a right one.
16. **Decide about names of people.** They enter the graph as employees if nobody forbids it. A definition alone did not keep all of them out.

### When you use the graph

17. **Always use graph and text together.** The graph holds only what fits the ontology and what the model found. On the last 16 questions about the policies, the graph alone answered 10 to 12, and both together answered 14 to 16.
18. **Give each fact its context.** A fact needs the name of its document and the heading above it. An amount needs the header of its column.
19. **Let code collect, compare and count.** The small model counts badly and forgets lines without saying so. It also chose devices with "50" in their name when the question asked for 5.0 kW. It should only choose the fitting lines. Code should compare exact values and check that no line got lost.
20. **Compare with the full text if all documents fit into one call.** For the first two sets, this gave the best lists. It costs about 20 cents per question, and a search costs about one cent.
21. **Check the search of your framework before you build a graph on it.** The full text search of runic 0.8.0 finds nothing for 180 of 181 questions, because every word must match. The search also has no way to look at passages directly. With a small change it found the passages for 147 questions, and with the finished changes for 169. The ontology cannot make up for such a gap.
22. **Limit what the graph gives to the model.** The present expansion of runic returns up to 1,253 relations for one question, and most of them do not fit. Give passages and facts their own share of the context. Sort the facts by the question before you cut them off. Without an order, the right fact is often the one that is lost.
23. **Search by words and by meaning.** Words alone found 153 questions with 20 passages, meaning alone 112, and both together 163. If each document also gets its best hit first, it is 169.
24. **Choose the length of the passages with a test.** With the same length of context, passages of 1,200 characters found 169 questions, and passages of 2,400 characters found 139.
25. **Do not expect much from the text around a hit.** The passages before and after a hit help if you show only ten passages. With 20 passages they add almost nothing on average.
26. **Search with other words too.** The documents often use other words than the question, or another language. Search words from the small model raised the right answers of the text search from 163 to 170.
27. **Ask about each document separately if the question is about all documents.** One search for "Which devices have a laser?" forgets devices. When the model decided about each document by its best passages, the right answers went from 22 to 28 of 30.
28. **Show doubtful entries, do not delete them.** The small model removed right entries from 16 of 33 lists when it could delete them alone. Now two answers must agree, and the entry is shown under "Not certain".

### When you judge the result

29. **Read the wrong answers yourself.** My expected lists were incomplete for 5 of 36 list questions. The model had found standards and laws that I had missed.
30. **Write new questions before each change.** Questions that you already know show that an error is fixed. Only new questions show that the change helps in general.
31. **Do not trust small differences.** The same text search got between 57 and 63 of 67, only because the model chose other search words. A change of the spaces in the prompt moved the complete lists for SICK from 11 to 10 of 12.
32. **Check single facts as well as totals.** Take a random sample and compare it with the page. `sample.py` prints one. The wrong height limit did not show up in any of the 62 STULZ questions. A sample of 24 values found it.

## Part 2. Where the concept is weakest

These are the points that I would attack first:

| Weak point | What is known | What would settle it |
|---|---|---|
| The ontology brings little gain for answers. | With the finished changes, runic answers 176 of 181 questions with graph and passages, and 170 with the passages alone and search words from the model. This lead is not larger than the differences in lesson 31. | New questions, and a comparison with the embedding model of the project. |
| All numbers of the new runic come from known questions. | I used the 181 questions and 36 lists to find the errors of the first version. The sets have at most 1,065 passages, and the vectors came from a weak model of the operating system. | New questions, a set of 200 documents, and a good embedding model. |
| Lists miss their limit. | runic gives 29 of 36 complete lists, and 31 with the entries under "Not certain". 21 of them are complete and clean. The limits are 31 and more than 27. General terms and similar things still get into the lists. | Better rules for what a type is, and new questions. Do not tune the prompts on the old questions any further. |
| Lists and counts show no clear gain over the text. | In the prototype, with the text added, the graph gave 31 of 36 complete lists, and the text search gave 25 to 27. Complete and clean were 24 and 25 to 27. On the last six questions that were asked only once, the text search was better with 6 to 5. | New questions about what several documents have in common. The graph was better there, but only on six questions. |
| The full text beats the graph on small sets. | It gave 21 of 24 complete and clean lists. I did not ask this way for STULZ, because one question would need about 250,000 tokens. | A set of documents that does not fit into one call, e.g. 200 documents. |
| Claude played every part. | Claude wrote the questions, marked the passages and made the decisions of the workshop. | A domain expert repeats a part of this without seeing the results. |
| Tables with a damaged header give wrong values. | One of 24 checked table values was wrong. Code now leaves out such rows. 3,890 of 4,530 values are confirmed by a second program, and the others are not. | A better reader for merged cells, e.g. Docling, and a check of 200 values by a person. |
| One reading misses many things. | It finds 71% to 97% of the marked things, depending on the group. | Test smaller passages or a second question about what is missing. |
| Many things have no relation. | 12% for SICK and for STULZ, and 25% for the policies. The limit is 15%. | Another round with `refine.py`, or fewer types. |
| German and English names stay apart. | "Mitarbeiter" and "employee" are two nodes. | Join the names with a translation step and count the nodes again. |
| Local models are untested. | All numbers come from Haiku 5.5. | Run `check.sh` with Gemma 4 and Inkling 2 Mini. |
| Pictures and very large tables are untested. | The longest table has 104 rows. Pictures and drawings were not read, only the text in them. | Use documents with floor plans, title blocks and tables with thousands of rows. |
| The app and the workshop exist only as a description. | No customer has seen the graph. | Show the ontology to one customer with a simple page. |

## Part 3. Instructions for Claude

### Start of a new round

1. Read this file, then sections 3 and 14 of the concept, then [`prototype/README.md`](prototype/README.md).
2. Run `prototype/check.sh` with `sick`, `majorel` and `stulz` before you change anything. You can run them at the same time. Each takes less than a minute and costs nothing, because the answers are stored in `prototype/runs/cache`. These are the expected results:

   | Search | SICK, of 53 | Majorel, of 48 | STULZ, of 50 |
   |---|---|---|---|
   | Path alone, "start given" | 50 | 36 | 41 |
   | Graph, "start found by the model" | 52 | 40 | 48 |
   | Text, 30 passages | 48 | 46 | 48 |
   | Graph and text | 52 | 46 | 49 |

   The check also prints the list questions. With graph and text, the lines that begin with "TOTAL both" must say 11 of 12 complete for SICK, 9 of 12 for Majorel and 11 of 12 for STULZ.

   The branch of runic has its own check. `run_runic.py` loads a set into runic and asks all questions or lists. These are the expected results:

   | Check | SICK | Majorel | STULZ |
   |---|---|---|---|
   | `answers`, right | 63 of 67 | 64 of 64 | 49 of 50 |
   | `lists`, complete of 12 | 10 | 8 | 11 |
   | `lists`, complete and clean of 12 | 6 | 6 | 9 |

   The commit `4166017` gives exactly these results, but 21 of 6,803 text values are not complete in its graphs. The line in `_add_values` in `runic/rag/facts.py` that joins several texts had cut or shortened them. This is fixed on 2026-12-27 in the folder of the branch, but not committed. All text values are complete now, and all scores are the same.

   Any change of a prompt in runic leads to new model calls. The first full run of all questions and lists cost $1.61, although a quarter of the answers to the questions was already stored.

   The search of runic 0.8.0 has its own check too, see [`probes/README.md`](probes/README.md). `runic_retrieval.py` must find 53, 49 and 45 questions in the line "the same as a retriever inside runic", and `runic_changes.py` must print only "ok".

3. Treat these decisions of the user as settled:
   - Drawings are mechanical drawings and building or floor plans.
   - Each project chooses between a cloud and a local model.
   - The user's team leads the customer workshop, and the customer gets no account.
   - Larger changes to runic are fine, including one edge type per relation.
   - Each set of documents gets its own ontology. Never merge them. After a change, the discovery of the SICK ontology must still work, and not only the finished file.

### When the user challenges the concept

1. State which claim is challenged and what evidence exists for it. Say so directly if there is none.
2. Test the claim with the documents before you defend it or change the text. A small test is better than an argument.
3. Write the new questions or mark the new passages before you make the change. All sets of questions and all groups of passages have been used. Name new ones `set: 11` in `questions.yaml`, also for STULZ, where sets 1 and 2 are used, and add a new group to `marked.yaml` and to the list in `measure.py`. `load.py` without a list of sets asks only the sets below 9. The groups A and B in `lists.yaml` are also used, so new list questions belong to a group C.
4. Look for the general cause of an error. Do not add a rule that fixes a single test question.
5. Report limits that are missed. Do not lower a limit to pass it.
6. Always show the result of the plain text search next to the result of the graph.

### Rules for changes

- Never edit an ontology in `examples` by hand. Add a decision to its `decisions.jsonl` with a reason and evidence. Then run `decide.py` with a new version number.
- Before a new version, copy the run folder. A folder with the name `runs/sick.<name>` belongs to the project `sick`.
- Every change to a type, a relation or a definition changes the prompt. All calls of the extraction then run again, which takes five to ten minutes and costs $0.80 to $1.90. Collect several changes before you start such a run.
- A change to the code that reads the answers costs nothing. Make such changes first.
- If you change `load.py` or an expected answer, score all versions again. Otherwise the numbers cannot be compared.
- Keep the results independent of the order of sets in Python. Sort them, because the prompts and the stored answers depend on it.
- After a round, update sections 3 and 14 of the concept, the README of the prototype, this file and your memory.

### Mistakes I made, so you can avoid them

- I compared the graph with a text search only in the second round. It should have been the first test.
- My first text search returned eight passages and looked weak with 30 of 53. With 30 passages it reached 45. Give the simple method a fair chance before you report a gain.
- I started two long runs shortly before the usage limit. More than 1,100 calls failed in each of them. The scripts now stop at the limit. Check the log for `failed: 0` before you use a result.
- I trusted a first suspicion about a wrong relation, dropped it after a small check, and then found it in the full data. Check the full data at once.
- One prompt asked for a judgment without showing the passages. The model refused, and I first took this for a technical error. Print the reason of each failed call.
- My first patterns for correct answers were too loose. They accepted "not contained" as an answer.
- I wrote one expected answer without checking the full table. Read the passage before you write a pattern.
- I took the source of a fact from the node. A shared node has sources in several documents, so the source has to come from the relation.

- I wrote expected lists with one search pattern, and it missed names with special spaces or unusual forms. Search with a second, wider pattern before you ask the model.
- I gave the graph several improvements and left the text search with the words of the question. The graph then looked twice as good. With search words from the model, the lead was gone. Before you write down a gain, improve the simple method with the same effort.
- I wrote new code that fills merged cells, and the test questions passed at once. I only found its wrong values because I compared a random sample with the page. Do this after every change to the reading of tables.
- I trusted `caffeinate -i` to keep the computer awake. It went to sleep anyway, and short commands seemed to take 15 minutes. Look at `pmset -g log` before you search for an error in the code.
- I used the score of the full text search of FalkorDB to sort the passages. It is different from run to run, so my first numbers could not be repeated. Run a measurement twice before you trust it.
- I looked only at the scores after I had fixed the errors of the review. All scores were the same, but one fix had damaged 13 more values. Compare every node and edge of the old and the new graph after a change to runic, and check that each value of the model is complete in the graph.
- I compared two versions on different sets of questions and saw a loss that did not exist. Compare only runs with the same questions.
- I compared a unit as a part of the text, so "25 m" was also equal to "25 mm". No test question showed this. I found it when I read the code again. Read new code once more after the tests pass.
- I wrote in the concept that runic reports joined names and keeps SRK50ZS-WF and SRK50ZSX-WF apart. Neither was true in the code. Check each sentence about the code against the code.
- I planned 13 changes for runic and never ran its search with a whole question. One run would have shown on the first day that it finds nothing. Run the existing code with real questions before you plan changes to it.
- My example in a prompt was about order numbers. The model then gave order numbers to a question for type codes. Use an example from another topic.

### Practical notes

- Use `prototype/.venv/bin/python`. The system Python has no YAML module. `requirements.txt` rebuilds the environment.
- Run full extractions in the background, and at most two at a time.
- Read the documents with `python -I`, because the files are untrusted input.
- The manuals are in `/Users/jens/Downloads/operating_instructions_*.pdf`. The policies are in `/Users/jens/Workspace/work/demodaten/majorel/Deutschland`. The STULZ manuals are in `/Users/jens/Workspace/work/demodaten/Stulz`. `wordcraft-cli convert` in `/Applications/WordCraft.app/Contents/MacOS` makes PDF files from them without a window.
- `prototype/runs` contains the text of the documents and names of people. Never publish that folder. Keep names of people out of the examples, the concept and your messages.
- The model calls use the signed-in `claude` command. An `OPENAI_API_KEY` exists in the environment. Do not use it without asking.
- The changes in runic have the numbers R1 to R23 in section 11 of the concept, in the steps A to E. Never give a number a new meaning, because this file and the memory refer to them.
- The question sets contain texts of customers and manufacturers. Never copy them into the runic repository.
- The changes for runic are in the branch `feature/rag-ontology-graph`, in the folder `/Users/jens/Workspace/projekte/runic/.claude/worktrees/rag-ontology-graph`. The user asked for them. They are committed there as `4166017` and not pushed. Do not touch the main folder of runic, because it has two modified Docker files that belong to the user.
- The generator is `python -m runic.rag generate`. `prototype/generate.py` and `prototype/contentgraph.py` were its draft and are only kept because two measurements use them.
- The repository `jenreh/runewright` on GitHub is public. Check for texts of customers and manufacturers before each push.
- Write all texts in the style of the skill `jenreh-core:plain-writing`.
