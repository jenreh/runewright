# Runewright: a concept for building ontologies from documents

Status: draft for review, 26 December 2026. Based on runic 0.8.0 and checked with three sets of documents. The changes for runic in section 11 are written and tested in a branch, but not released.

Runewright reads a set of documents and proposes an ontology for them. An ontology is the list of the kinds of things that occur in the documents, their attributes, and the relations that are allowed between them. Your team edits the ontology as a graph, tests it with the small model that will later use it, and agrees on it with the customer in a workshop. The result is one versioned file that runic loads to build the Graph RAG system.

Two other documents belong to this concept. The [UI spec](ui-spec.md) describes the screens of the app and the order in which we build them. The [design system](design-system.md) defines how the screens look.

A wright is a person who makes something, so a runewright makes runes. The name shows that the tool belongs to runic.

## 1. Summary

The main idea is that an ontology is only good if a small model can apply it the same way every time. Runewright therefore tests every draft with the target model, e.g., Haiku 5.5, and uses the result to improve the draft.

The concept makes seven decisions:

1. **The project questions give the ontology its shape.** The small model drafts the types from the questions that the finished system must answer. The documents then show which things fit no type and which types are confused.
2. **Code does the work that needs no judgment.** Code counts, groups, compares and validates. The small model only answers short questions with a fixed list of answers. People decide what ends up in the ontology.
3. **Prose, tables and drawings are read in different ways.** All three produce the same kind of evidence record, so the later steps do not need to know the source.
4. **The model never reads a large table row by row.** It sees the header, some rows and a profile of each column. Code then loads all values.
5. **Drawings are used for their text.** Runewright reads title blocks, parts lists and room labels. It does not count symbols, because current models are not reliable at that.
6. **runic changes, and its search comes first.** The full text search of runic 0.8.0 finds nothing for 180 of the 181 test questions, and no search looks at the passages directly. The changes in section 11 repair this. They also give runic the ontology with descriptions, a closed list of relations, and stored attributes and metadata. Every thing in the graph leads to the passages from which it was read. runic can also generate the classes and the pipeline from the ontology file.
7. **The graph is never used alone.** Every answer uses passages from the text and facts from the graph together. In the tests, the graph alone missed details that were still in the text. Questions for lists and counts have their own step, in which code collects and counts.

I built the steps as a [prototype](../prototype) and ran them on three sets of documents. Each set has its own ontology.

| Documents | Ontology | Correct answers from graph and text together |
|---|---|---|
| Five SICK manuals with 263 pages | [`sick-manuals.ontology.yaml`](../examples/sick-manuals.ontology.yaml), 12 types and 14 relations | 64 of 67 |
| Sixteen policies and guidelines of Majorel and Bertelsmann | [`majorel-policies.ontology.yaml`](../examples/majorel-policies.ontology.yaml), 13 types and 18 relations | 60 of 64 |
| Two STULZ manuals for air conditioning with 448 pages | [`stulz-climate.ontology.yaml`](../examples/stulz-climate.ontology.yaml), 12 types and 15 relations | 49 of 50 |

All three ontologies pass all structure checks, and every project question has a path through them. The prototype loaded all three into runic. It had to write the relations itself, because runic 0.8.0 has only one relation type.

The same test shows a limit of the idea. A plain text search answered 57 of 67, 58 of 64 and 48 of 50 of the same questions, and up to 63 of 67 with other search words. For questions about single facts, the ontology therefore brings little or no gain over a good text search.

I expected a larger gain for questions that need a complete list or a count, so a third test asked 24 of them. Graph and text together gave 20 complete lists, and a good text search gave 18. The lists from the graph had more wrong entries. Twelve more questions about the STULZ manuals gave 11 complete lists with the graph and 10 with the text search. A clear gain for answers is therefore not shown for either kind of question.

What remains is a checked structure that people can discuss, and no customer has tried this yet. This result also changed the plan for runic. The largest measured improvement there comes from the search and not from the ontology.

The changes for runic are now written. With them, runic itself answers 176 of the 181 questions with graph and passages together, and 170 with the passages alone. 29 of 36 lists are complete, but only 21 of these have at most 10% wrong entries, which misses the limit. I used the same questions to improve the code, so new questions must confirm these numbers. Section 3 has the results. Section 14 lists what is still untested, and [`LESSONS-LEARNED.md`](../LESSONS-LEARNED.md) collects the experience from the tests.

## 2. Scope

Version 1 includes:

- PDF, Word, PowerPoint, Excel, CSV, HTML and image files
- prose, large technical tables, mechanical drawings, and building or floor plans
- a cloud profile with Haiku 5.5 and a local profile with Gemma 4 or Inkling 2 Mini, chosen per project
- a workbench for your team, a workshop view for customer meetings, and a link that lets the customer read a fixed version
- corrections of single facts by hand, which are kept when the documents are read again
- export to runic, with a migration when the ontology changes

Version 1 does not include:

- piping diagrams and electrical schematics
- measuring geometry, checking tolerances, or counting symbols such as doors
- customer accounts or comments through the shared link
- filling the production graph, which stays the job of runic
- changing facts directly in the production graph, because the next ingestion would overwrite the change
- logical reasoning as in OWL

## 3. What the design is based on

### Published results

| Finding | Source | What follows for Runewright |
|---|---|---|
| The method extracts open statements first and then merges relation names and types. On one test set, over 90% of the types it found matched the reference. A seed vocabulary raised the score on another test from 85.87% to 88.00%. The models had 80 and 120 billion parameters. | [AutoOntic](https://arxiv.org/abs/2611.15467) | Use the same order of steps. Offer starter vocabularies. Do not assume the same quality from small models. |
| Planning first gave most of the improvement, and questions from users were used for both drafting and testing. | [Multi-agent ontology study](https://arxiv.org/abs/2604.23090) | A project starts with the questions the graph must answer. |
| Automatic drafts were weak in scope and hierarchy, with a fuzzy F1 of 0.724 in one domain. | [OntoEKG](https://arxiv.org/abs/2602.01276) | People review every type and relation. |
| Types, attributes and relations of tables can be inferred from headers and cell values. | [Conceptual schema inference](https://arxiv.org/abs/2509.04632) | Work with column profiles. |
| The best model counted doors correctly on 39% of 120 floor plans. Qwen3-VL-8B, a small model, managed 9%. Reading text on drawings reached up to 95% with the top models. | [AECV-Bench](https://arxiv.org/abs/2601.04819) | Read labels. Do not count symbols. |
| A model trained on mechanical drawings reached an F1 of 0.965 for tolerance frames but only 0.533 for title blocks. | [From Drawings to Decisions](https://arxiv.org/abs/2506.17374) | Check every title block value against a second source. |
| Small models answered 37% to 41% of questions about piping diagrams correctly from the image, and 74% to 76% when they could query a graph recovered from the image. | [arXiv 2609.05880](https://arxiv.org/abs/2609.05880) | Read first, then build structure from what was read. The result is for a different drawing type. |

### Our own small tests

I ran these tests on 25 December 2026. The scripts are in [`probes/`](../probes). All texts and tables are invented, so the numbers show a direction and do not predict quality on customer documents.

**Test 1. How Haiku 5.5 applies an ontology.** The input was ten sentences that name ten things 35 times. Each prompt ran three times.

| Prompt | Same type for the same thing | Nodes for the 10 things | Different relation names | Relations that fit the allowed list |
|---|---|---|---|---|
| Type names only, as in runic 0.8.0 | 33 to 34 of 35 | 11 to 12 | 21 to 24 | no list |
| Plus definitions and a closed relation list | 33 of 35 | 11 | 6 | 20 of 22 to 22 of 23 |
| Plus two overlapping types merged | 35 of 35 | 10 | 6 | all |
| The example ontology file, compiled | 35 of 35 | 10 | 6 | all |

This has three consequences:

- Definitions and a closed list stopped the model from inventing relation names. They did not make the types more consistent.
- The model kept confusing "Equipment" and "Assembly" for the same skid, even though both were defined. Only merging the two types solved it. A test that finds such pairs is therefore more useful than longer definitions.
- With runic's current prompt, the model turned values such as "16 bar" into entities of type "Requirement". The compiled file says that such values are attributes, and this did not happen.

In the last row the model also had to copy a passage from the text for each result. All 179 passages were exact, so code can check them. I chose the merged pair after seeing the first results on the same sentences. The product must confirm each change on documents that were not used to find it.

The 120 calls took 49 seconds and cost $0.066 at list price.

**Test 2. Tables from column profiles.** Haiku described three German tables, one of them with 5,000 rows, without seeing any rows. I ran the test twice with three runs per table. Each time it gave the expected role to 44 of 48 columns and the correct unit in 12 of 12 cases. It always recognized what a row stands for. Seven of the eight misses were the same error, because "Benennung" and "Bezeichnung" had few distinct values and were taken for categories.

**Test 3. What runic 0.8.0 does today.** I ran runic with an embedded FalkorDB and a fake extractor.

| Observation | Effect |
|---|---|
| The same thing with two types becomes two nodes. | Confused types split the graph. |
| The extractor receives only type names. | Definitions in the ontology have no effect. |
| After the ontology changed, the cached extraction was reused and the model was not called. | An improved ontology seems to change nothing. |
| Ingested nodes carry only the label `Entity`. A query for the subtype finds nothing, and its fields stay empty. | Typed attributes are lost. |
| Expansion follows relations only in their stored direction. Starting at a hall found no machines in it. | A question that starts at a place does not reach the things in it through expansion. |
| When a second document confirms a relation, the first source is overwritten. | You cannot show how well a relation is supported. |

### Test with five product manuals

The three tests above use invented data. I therefore also ran the [prototype](../prototype) on five German SICK manuals with 263 pages. They describe a camera that reads codes, a fork sensor, a distance sensor and two safety systems. All calls used Haiku 5.5.

No customer took part. I made the decisions that belong to the team and the customer, and I marked the test passages myself. The file [`sick-manuals.decisions.jsonl`](../examples/sick-manuals.decisions.jsonl) lists the 28 decisions with their reasons. Because nobody from the customer has confirmed anything, every item in the ontology has the status "proposed".

**From the manuals to a draft.** The reader made 508 records from the manuals, which are 288 passages, 130 tables and 90 figures with captions. Haiku named 3,763 things and relations in 422 of these records, and 99% of its quotes were exact. It used 552 different terms for the kinds of things and 810 names for relations.

My first design merged such terms in pairs, and this failed. I compared the 70 most frequent terms in 149 pairs. Haiku called three pairs the same, and it changed its answer in eight pairs when the order was changed. After merging, 67 of the 70 terms were left.

In the second design, Haiku drafted the types from the eight project questions and a list of the frequent terms. Code then showed it which terms fit no type and which types it confused. After two such rounds, 94% of the named things fit one of 12 types.

**From the draft to the final version.** I asked 53 questions with known answers, e.g., "Which protection class does the Lector85x have?". For each question, code followed the paths of the matching project question through the graph. Haiku then answered only from the facts on these paths.

| Version | Change | Correct answers, of 53 |
|---|---|---|
| 0.1.0 | Draft of the small model, without any decision | 32 |
| 0.2.0 | 15 decisions, mostly clearer definitions | 32 |
| 0.3.0 | 8 decisions after a search for gaps in the graph | 44 |
| 0.4.0 | 2 decisions and a better table reader | 46 |
| 0.5.0 | 3 decisions that link norms to values, and one more correction of the table reader | 50 |

The questions are in four sets. I wrote set 1 first and each later set before the version that it checks. Set 2 went from 10 to 13 of 15 with version 0.3.0, and set 3 went from 9 to 10 of 12 with version 0.4.0. Set 4 had 10 of 10 before and after version 0.5.0, so the gain of that version comes from questions that I already knew. One expected answer in set 4 was wrong. I corrected it and scored all versions again.

**How consistent the final version is.** I ran it three times on 89 passages in four groups. Group 4 was drawn at random after version 0.4.0 was fixed, and I changed nothing because of its results. The other groups had already been used to check earlier versions.

| Measure | Limit | Group 4, 15 passages | Group 3, 14 passages | Group 2, 17 passages | Group 1, 43 passages |
|---|---|---|---|---|---|
| Same name gets the same type | at least 95% | 98.3% | 95.7% | 99.0% | 96.6% |
| Nodes per thing | at most 1.05 | 1.03 | **1.09** | 1.02 | **1.07** |
| Allowed relations | at least 95% | 100% | 96.9% | 98.7% | 98.8% |
| Exact quotes | at least 98% | **97.8%** | 99.2% | 99.5% | 98.9% |
| Things of type "Other" | at most 10% | **11.2%** | 4.2% | 0.9% | 2.1% |
| Marked things found by one reading | at least 90% | **70.6%** | **77.8%** | 97.2% | **86.0%** |
| Marked things found by two readings | at least 90% | **76.2%** | 90.7% | 100% | 92.5% |

Values in bold miss the limit. The types and relations are consistent, but one reading of a passage misses many things. A second reading finds more of them. With version 0.4.0 I read all manuals twice and still got the same 36 of 43 correct answers that I had at that point.

**How correct the content is.** I compared a random sample from the final extraction with the text of the manuals. Of 40 relations, 35 were correct, one was doubtful and four were wrong. Of 30 things, 27 were correct, one was doubtful and two were wrong. All six errors came from tables in which the model had chosen the wrong column or row type, e.g., a question from a checklist became an accessory.

**What I changed in the concept because of this test:**

| Observation | Change |
|---|---|
| Merging terms in pairs leaves almost all terms. | Types are drafted from the questions, see section 6. |
| Terminal Q1 and "supply voltage" exist in several products. By name alone they would become one node. | A type can be marked as unique only `within` another type, see section 7. |
| Of 80 measured properties, only one occurs in two manuals. | One general type for technical data replaces many attributes, see section 6. |
| Most passages say "the device" and never the product name. | The product of each document is found once and passed to every later call, see section 5. |
| Version 0.2.0 met the structure checks, but 64% of the faults and 69% of the procedures had no relation. | The test searches for such gaps, see section 8. This gave the largest gain in answers. |
| A question about one product was answered with a passage about another product, because both name the same norm. | Each relation keeps its own sources, see R7 in section 11. |
| One manual is a scan with poor text recognition. No table was found in it. | The reader checks the text quality first, see section 5. |

One reading of all manuals took about five minutes and cost up to $0.80. The proposals cost $0.51 and the draft $0.28.

### Second test with sixteen policies

The second test had two aims. Runewright should build an ontology for documents of a different kind, and it should find the ontology of the manuals again with the changed scripts.

The new documents are 16 Word files from Majorel and Bertelsmann in German and English, e.g., a travel policy and a framework against payment fraud. The reader made 640 records from them, which are 610 passages and 30 tables. Pictures in these files were not read. I wrote 64 questions and marked 26 passages before I saw the results they check. Again no customer and no domain expert took part.

**Finding the ontology of the manuals again.** I repeated all steps from the beginning. The small model wrote the profile, the draft and all 32 corrections. No person made a decision. The result is [`sick-manuals.discovered-0.2.0.yaml`](../examples/sick-manuals.discovered-0.2.0.yaml). It is valid and has 12 types and 14 relations.

**The ontology of the policies.** The small model wrote the draft and 39 corrections. I then made nine decisions in place of the workshop. The most important one added the type Prohibition, because excluded choices and forbidden behaviour had no fitting type. Another one says that the type Employee is for roles and not for names of people. I also corrected the words of the project profile and the subject of 3 of the 16 documents.

**Results.** Each question was answered in four ways. "Path alone" gets the right start and project question from the test. In "graph", the model has to find both. "Text" is a plain word search that returns 30 passages. "Graph and text" uses the facts from the graph and eight passages.

| Ontology | Path alone | Graph | Text | Graph and text |
|---|---|---|---|---|
| Manuals, first draft of the first test | 36 of 67 | 54 | 57 | 62 |
| Manuals, new draft | 40 of 67 | 59 | 63 | 62 |
| Manuals, new draft with the corrections of the model | 58 of 67 | 60 | 63 | 63 |
| Manuals, finished version 0.5.0 | 55 of 67 | 63 | 57 | 64 |
| Policies, draft 0.1.0 | 28 of 64 | 53 | 58 | 63 |
| Policies, 0.2.0 with the corrections of the model | 37 of 64 | 52 | 57 | 61 |
| Policies, 0.3.0 with nine decisions | 41 of 64 | 53 | 58 | 60 |

The text search always has the same passages, but the model chooses the search words again for each version. Its result for the manuals varies between 57 and 63 for this reason. Differences of this size therefore prove nothing.

The results show four things:

- The corrections of the small model make the paths much better. With the path alone, the manuals rise from 40 to 58 and the policies from 28 to 37.
- The better paths do not lead to better final answers. With graph and text together, all versions are within four questions of each other.
- The graph alone is weaker than the text on new questions. The last 16 questions about the policies were asked only once, after all changes. The graph answered 10 to 12 of them, the text 15 or 16, and both together 14 to 16.
- Questions about several documents were hard at first, e.g., "Which policies mention the exchange rate?". In the first run, no variant answered more than half of them. After a change to the search, graph and text together answered 12 of 14 for the manuals and 14 of 16 for the policies. This change is described in section 11.

**How consistent the ontology of the policies is.** I ran version 0.3.0 three times on the 26 marked passages.

| Measure | Limit | Result |
|---|---|---|
| Same name gets the same type | at least 95% | 98.6% |
| Nodes per thing | at most 1.05 | 1.03 |
| Allowed relations | at least 95% | 99.7% |
| Exact quotes | at least 98% | **97.0%** |
| Things of type "Other" | at most 10% | 2.0% |
| Marked things found by one reading | at least 90% | **88.5%** |
| Marked things found by two readings | at least 90% | 90.6% |
| Things without a relation | at most 15% | **25%** |

Values in bold miss the limit. In a random sample of 50 relations, 44 were correct, five were doubtful and one was wrong. Two names of people were still in the graph in spite of the definition.

**What I changed in the concept because of this test:**

| Observation | Change |
|---|---|
| The model refused to say whether two documents mean the same thing, because the question did not show the passages. | Every question that needs a judgment shows the passages, see section 6. |
| The corrections that I made by hand in the first test follow a fixed pattern. | The small model now proposes them from the gaps, see section 8. |
| The model named the wrong subject or wrong other names for 3 of 16 documents. | The team confirms the subject of each document, see section 5. |
| Word files store text boxes in any order, so names stood next to the wrong duty. | The reader pairs text boxes by their position on the page, see section 5. |
| Amounts from tables lost the header of their column. | The header becomes part of the name of the value, see section 5. |
| Details that fit no type are missing in the graph. | Answers always use graph and text together, see section 11. |
| Names of people were stored as employees. | The project decides whether names are allowed, and code checks it, see section 13. |

### Third test with lists and counts

The first two tests asked mostly for single facts. The third test asks for complete lists and counts, e.g. "Which standards are named in at least two of the five manuals?". I expected the largest gain from the graph there.

I wrote 12 questions for each set of documents from the text, before I saw any answer. Six of them (group A) were used to find errors in the new step. The other six (group B) were asked once, after the last change of the step.

**The new step.** The small model chooses the types, the documents and the number of documents in which a thing must be named. Code then collects every thing of these types from the graph and cuts nothing off. The model chooses the fitting things in parts of 40 lines and joins different spellings. Code counts. At the end, the model reads 30 passages from the text search and adds what the graph does not have.

**The text search.** I gave the text search two chances. First it only used the words of the question. Then the small model also chose search words and documents, as in the second test. The second form is much better, so it is the fair comparison.

**Results.** A list is complete if it has every expected thing. It is complete and clean if, in addition, at most 10% of its entries are wrong. Group B is the fairer group, because I did not change the graph step after its questions were asked. I added the text search with words from the model later, when I already knew the questions, but I tried only one version of it.

| Way | Complete, all 24 | Complete and clean, all 24 | Complete, 12 of group B | Complete and clean, group B | Expected things found, all 24 |
|---|---|---|---|---|---|
| Text, words of the question, 30 passages | 10 | 10 | 6 | 6 | 46% |
| Text, words of the question, 100 passages | 13 | 13 | 7 | 7 | 68% |
| Text, words from the model, 30 passages | 15 | 15 | 9 | 9 | 79% |
| Text, words from the model, 100 passages | 18 | 18 | 10 | 10 | 86% |
| Graph alone | 15 | 11 | 6 | 4 | 88% |
| Graph, then text for what is missing | 20 | 15 | 10 | 7 | 96% |
| The full text of all documents | 21 | 21 | 10 | 10 | 97% |

The results show five things:

- The graph has no clear lead for lists and counts either. With the text added, it gave 20 complete lists, and the best text search gave 18. In group B, both gave 10 of 12.
- The lists from the graph contain more wrong entries, e.g. an EU directive in a list of standards. If wrong entries count as errors, the best text search is ahead with 18 to 15.
- The graph found more of the expected things, with 96% against 86%. This is useful if a person checks the list afterwards, because removing an entry is easier than finding a missing one.
- The graph was better in one narrow case, which is a question about things that several documents have in common. It gave 4 of 6 complete lists for questions about several documents, and the text search gave 2. Six questions are too few to be sure.
- Reading the full text is the best way for sets of this size. It cost about 20 cents per question. The graph and the text search cost about one cent each, but the graph also needs the extraction, which costs about one dollar per set. The full text only works while all documents fit into one call. I have not tested a larger set.

For the manuals, the finished ontology gave 11 of 12 complete lists, and the version without any human decision gave 6. For the policies, version 0.3.0 gave 9 of 12, and the draft gave 8. The work on the ontology therefore had an effect on lists, at least for the manuals.

The test is small, and a difference of two or three questions can be chance. My expected lists were incomplete for some questions. I corrected them after I had seen the answers, by reading the text again, and I applied each correction to all ways.

**What I changed in the concept because of this test:**

| Observation | Change |
|---|---|
| The model counted documents wrongly. | Code counts and filters. The model only says what must be counted. |
| The graph did not know every document that names a thing, e.g. it knew NFPA 79 for only one of two manuals. | Code looks up each name in the text of all documents. |
| The model overlooked lines in a list of 40. | It chooses twice, the second time in reverse order. Lines that it forgets when it joins spellings are added again by code. |
| The model replaced a name with an abbreviation from its own knowledge. | Code accepts only names that are in the lines. |
| The model mixed up two lists of excluded services. | Each line shows its section, the sentence before the list or the headings of the table. |
| A thing was missing in the graph because the extraction had missed it. | The text search adds missing things at the end. |

### Fourth test with two climate manuals

The fourth test used two German manuals of STULZ. One is a technical handbook with 360 pages about many indoor and outdoor units. The other is a manual with 88 pages about a series of water chillers. They got their own ontology. These documents are different from the earlier ones in two ways. One document describes many products and not only one, and most facts stand in tables with one product in each column.

I wrote 50 questions, 12 list questions and the marked passages before I saw any result. One half (set 1 and group A) was used to find errors. The other half (set 2 and group B) was asked once, after the last change to the search.

**The ontology.** The steps from the policies worked again, but the first draft had two gaps. It chose the type "Device" as the holder of measured values, and one question had no path. Code now adds the general type for values when the model does not propose a holder. I made 10 decisions in place of the workshop and accepted 30 of 33 proposals of the small model. The result has 12 types and 15 relations.

**The graph.** It has 9,015 things and 8,433 relations. About 5,560 of the things are values, e.g. a cooling capacity. No relation breaks the rules of the ontology. One full extraction needed about 1,100 calls and cost $1.91.

| Search | Set 1, 25 questions | Set 2, 25 questions asked once | All 50 |
|---|---|---|---|
| Path alone, start given | 21 | 20 | 41 |
| Graph, start found by the model | 24 | 24 | 48 |
| Text search only, 30 passages | 25 | 23 | 48 |
| Graph and text together | 25 | 24 | **49** |

Before I fixed the errors that set 1 showed, the four rows of set 1 were 19, 23, 22 and 24. Two of my own start names were also wrong. Some of the fixes helped the text search as well.

| Lists and counts | Complete, all 12 | Complete and clean, all 12 | Complete, group B |
|---|---|---|---|
| Text, words of the question, 30 passages | 6 | 6 | 4 of 6 |
| Text, words from the model, 30 passages | 10 | 10 | **6 of 6** |
| Text, words from the model, 100 passages | 9 | 9 | 5 of 6 |
| Graph alone | **11** | 10 | 5 of 6 |
| Graph, then text for what is missing | **11** | 9 | 5 of 6 |

The text search was better on the six questions that were asked only once. The graph failed on one of them, because the model answered with the names of manuals and not with the names of devices. I did not ask with the full text here, because one question would need about 250,000 tokens.

| Measure on nine marked passages, read three times | Limit | Result |
|---|---|---|
| Same name gets the same type | at least 95% | 99.1% |
| Nodes per thing | at most 1.05 | 1.02 |
| Relations that the ontology allows | at least 95% | 98.6% |
| Exact quotes | at least 98% | **just below 98%** |
| Type "Other" | at most 10% | 0% |
| Marked things found by one reading | at least 90% | 97.2% |
| Things without a relation | at most 15% | 12% |

**A check of single facts.** I compared 30 random relations that the model had read with their passages. 26 were correct, three were doubtful and one was wrong. I also compared 24 random values that code had read from tables. 23 were correct and one was wrong. The wrong one was serious. The reader had damaged the header of a table, and code then gave several outdoor units a height limit of 10 m, although the page says 15 m or 20 m. No test question had shown this error.

I fixed it after the closed questions had been asked. Code now leaves out a table row if it cannot tell to which column a value belongs. The numbers above are from after this fix. The graph alone lost one question of set 1 by it, and set 2 did not change. In a second check, 3,890 of 4,530 table values stand in the column of their own product. The others come from merged cells, turned tables or the text, and a program cannot confirm them in this simple way.

**What I changed in the concept because of this test:**

| Observation | Change |
|---|---|
| One document describes many products, so "the subject of the document" is not enough. | The model gets a different instruction for such documents, and each fact names its own product, see section 5. |
| The model lost values in tables with one product in each column. | Code reads these tables. The model only says what the columns and rows mean, see section 5. |
| A value in a damaged table went to the wrong product. | Code leaves out values without a clear column, see section 5. |
| Drawings on rotated pages, a table of dots and tables with a second header were read wrongly. | The reader turns the text, reads dots as "yes" and repeats the header, see section 5. |
| Long passages were cut before the row that has the answer. | The search shows the part of the passage that fits the question, see section 11. |
| Short names such as the error code E47 were not found in a question. | A short name counts if it has letters and digits, see section 11. |
| The model chose devices with "50" in their name in place of a capacity of 5.0 kW. | Code compares exact values in list questions, see section 11. |

### Check of the present search in runic

The tests above used the search of the prototype. I therefore asked what runic 0.8.0 itself finds for the same 181 questions. The script [`runic_retrieval.py`](../probes/runic_retrieval.py) writes the passages, things and relations of all three sets into an embedded FalkorDB with the writer of runic, and then it searches with runic. It calls no model. A question counts as found if the returned passages contain the expected answer.

| Search | Found with 10 passages | Found with 30 passages |
|---|---|---|
| Present full text search of runic | 1 | 1 |
| Things that have any word of the question, and their passages in the present order | 73 | 97 |
| The same passages, sorted by how well they fit the question | 90 | 118 |
| Passages searched directly, any word may match | 16 | 39 |
| The same, sorted by score before the list is cut | 51 | 77 |
| The best 200 of these without stop words, sorted again with BM25 | 125 | 147 |
| Passages of the last search and passages of the things, joined by rank | 121 | 140 |
| Word search of the prototype | 126 | 145 |

BM25 is a common formula that gives rare words more weight and long passages less. The code of runic explains these numbers:

- runic sends the question to FalkorDB as it is. FalkorDB then returns only entries that contain every word of the question.
- Some signs have a special meaning in this search. A search for "SRK50ZS-WF" finds nothing, because the hyphen excludes the word after it. A search for "UE410-SD: LED blinkt" ends with an error.
- The list is cut before it is sorted by score.
- No search looks at the passages directly. runic first finds things and then takes the passages that mention them, in the order of the document. A passage without a found thing cannot be reached.

The script also showed these points:

| Observation | Numbers |
|---|---|
| The present expansion with two steps returns many relations, and runic gives all of them to the model. | The median per question is 263 for the SICK manuals, 193 for the policies and 46 for the STULZ manuals. The largest number is 1,253. Only 18% to 36% have a type that the question needs. |
| The mode `auto` decides by the number of words and by a list of English words such as "all". | It sends 86 of 181 questions, and 16 of the 36 list questions, only to the vector search for things and their neighbors. |
| Many names differ in one character, e.g. SRK50ZS-WF and SRK50ZSX-WF. runic joins things of the same type whose embeddings are similar. | 627 of 1,186 names with letters and digits have such a neighbor of the same type. The limit of 0.92 is already reached at a cosine of 0.84. |
| A name can get two types in one document. runic takes the first type for the key and stores the last one in the node. | This happens to 172 names. |
| A relation can have several sources, but runic keeps one. | This concerns 573 of 12,297 relations. |

**What this check does not show.** This check had no embedding model, so the vector search is missing. The standard modes of runic use it, and they will find more than the first row. The passages were also cut by my reader and not by runic. The three sets are small, so 200 passages are 23% to 39% of a whole set. When only the best 50 were sorted again, 121 questions were found. A larger set therefore needs a better first search.

### Check of facts corrected by hand

In the workbench, a person can add, change or remove a single fact. The small model does not find the same facts in every reading. I therefore checked how a correction can find its fact again after a new reading. I used the stored readings of the tests and called no model. The check covers 43 passages of the SICK manuals, 79 of the policies and 9 of the STULZ manuals. Each passage had been read three times with the same ontology. I compared every pair of readings, which gives 3,246 cases for relations. In the prototype, the key of a thing consists of its type, its name and its owner. The key of a relation consists of its name and the keys of both ends.

| What the other reading has | SICK manuals | Policies | STULZ manuals | All |
|---|---|---|---|---|
| The relation with the same key | 66% | 53% | 64% | 59% |
| The same names and the same relation on the page, but another type or owner | under 1% | 1% | 4% | 1% |
| Only a similar relation | 4% | 13% | 9% | 9% |
| Nothing that fits | 29% | 33% | 22% | 30% |

The check also showed these points:

- 70% of the things have the same key in the other reading.
- If code always takes the most similar thing, it takes a wrong one in 2% of the cases in which the right one is missing.
- 65% of 12,810 quotes occur only once in their document. With the 40 characters before and after the quote, the place is clear for 87%.
- When a thing was found twice with a value, the value was the same in 180 cases and different in 22 cases.
- 2% to 5% of the names in one document stand for several things in the graph.

I also corrected the graph for one question that had a wrong answer, "Wie wird ein Diskrepanzfehler gelöscht?". The expected answer names a check of the sensors, but no relation connected this check with the fault. Adding the relation was not enough. The fault was in the graph twice, once inside "UE410 Safeguard Detector Box" and once inside "Sicherheits-Auswertemodul". The question only reached the first one, but the new relation belonged to the second one. After I had joined the two and added the relation, the check of the sensors was among the facts for the question. I did not ask the model for a new answer.

The three graphs have 2,405 pairs of things with the same name in one document. I counted how the two things of a pair differ:

| What I counted | SICK manuals | Policies | STULZ manuals | All |
|---|---|---|---|---|
| Pairs with the same type but different owners | 189 | 30 | 1,906 | 2,125 |
| Of these, pairs in which both things have a value | 105 | 28 | 278 | 411 |
| Of these, pairs in which the two values differ | 89 | 8 | 186 | 283 |
| Pairs with different types | 42 | 29 | 209 | 280 |
| Of these, pairs that would lose a relation after joining | 36 | 19 | 143 | 198 |

For the last row, I assumed that the thing with more sources stays. A relation is lost if the ontology does not allow it for the type that stays.

I also checked whether both things of a pair are found again in another reading, by their key or by their quote. The stored readings have only 26 such cases. Both things were found in 8 cases, one in 17 cases and none in 1 case. In 6 of the 26 cases, the other reading had a thing with this name that code could not match.

**What this check does not show.** Nobody has corrected facts over several readings yet. I used relations that the model had found as if a person had added them. A person will mostly add facts that the model misses, so the share of the last row will be higher for these.

### Test of the content layer

The things in the graph lead to passages, and a search can add the text around a passage. I therefore tested how long a passage should be, how it should be found and what should be shown around it. This test used the same 181 questions and no language model. A question counts as found if the context holds every expected part of the answer. A longer context always finds more, so the length has to be compared too. The embeddings came from a small model of the operating system, so they show a lower limit.

| Search | 10 passages | 20 passages | 30 passages |
|---|---|---|---|
| Meaning only | 86 | 112 | 124 |
| Words only | 138 | 153 | 158 |
| Both, joined by rank | 137 | 163 | 166 |
| Both, each document first | 139 | **169** | 169 |

| Length of a passage | Passages | Found, of 181 |
|---|---|---|
| 800 characters | 30 | 166 |
| **1,200 characters** | 20 | **169** |
| 1,800 characters | 13 | 151 |
| 2,400 characters | 10 | 139 |

The four rows of the second table have a context of about the same length. I therefore chose 1,200 characters and 20 passages.

| Added to the best passages | With 10 passages | With 20 passages | Mean length with 20 passages |
|---|---|---|---|
| Nothing | 139 | 169 | 15,944 characters |
| The passages before and after the best three hits | 147 | 170 | 19,063 characters |
| The passages before and after all hits | 153 | 171 | 38,670 characters |
| The page of the best three hits | 147 | 170 | |
| The section of the best three hits | 144 | 169 | |
| Facts from the graph | 144 | 169 | |
| Both the passages around the best three hits and facts | 152 | 170 | 25,056 characters |

The text around a hit helps when there are only a few passages. With 20 passages, it adds almost nothing on average. The same was true for the answers of Haiku. It answered 147 questions with 20 passages alone, 142 with the passages around the best three hits, 148 with facts and 149 with both. These differences are too small to prove anything. runic still shows the passages around the three best hits, because a sentence is often continued in the next passage and the cost is small. A project can turn this off.

### Check of the changes inside runic

After all changes from section 11 were written, I loaded the three sets into runic itself and asked the same questions again. runic cut the passages, checked the facts, planned the questions and wrote the lists. Only the stored readings of the small model were used again. The script is [`run_runic.py`](../prototype/run_runic.py).

| Set | Documents | Passages | Things | Relations | Gaps |
|---|---|---|---|---|---|
| SICK manuals | 5 | 540 | 1,929 | 1,830 | none |
| Policies | 16 | 666 | 2,367 | 2,034 | none |
| STULZ manuals | 2 | 1,065 | 8,634 | 8,420 | none |

A second ingestion changed nothing. All 19,627 things and 13,620 relations that the model or the code had read are either in the graph at their passage or in the report with a reason.

| Right answers | SICK, of 67 | Policies, of 64 | STULZ, of 50 | All, of 181 | About single documents, of 151 | About several documents, of 30 |
|---|---|---|---|---|---|---|
| Passages only, words of the question | 60 | 55 | 48 | 163 | 139 | 24 |
| Passages only, also with search words from the model | 62 | 61 | 47 | 170 | 142 | 28 |
| Graph and passages, first version | 56 | 59 | 49 | 164 | 142 | 22 |
| **Graph and passages, final version** | **63** | **64** | **49** | **176** | **148** | **28** |

| Lists and counts, 12 for each set | SICK | Policies | STULZ | All, of 36 |
|---|---|---|---|---|
| Complete | 10 | 8 | 11 | **29** |
| Complete together with the entries under "Not certain" | 10 | 9 | 12 | 31 |
| Complete with at most 10% wrong entries | 6 | 6 | 9 | **21** |
| The count is equal to the number of lines | 12 | 12 | 12 | 36 |

The first version also had 29 complete lists, but only 16 of them had at most 10% wrong entries. It missed 17 of the 181 questions. I looked for general causes and found these:

- The facts were cut off at 60 without an order, so the right fact was often missing. Now they are sorted by the question first.
- Questions about several devices got an answer from the graph alone. Now the model decides about each document by its passages.
- The search did not use the words of the plan, although documents and questions often use different words.
- The comparison of exact values looked at two values per thing, and the right one could be the third.

**The extraction prompt of runic.** Haiku read the ten invented sentences of test 1 through runic, three times. Each time it gave the same type in 35 of 35 cases, used 6 relation names, and all relations were allowed. All quotes were exact.

**What this check does not show.** I used the 181 questions to find the errors of the first version, so the final numbers are too good. The lead of the graph over the passages is 6 of 181 questions. In an earlier test, the same text search answered between 57 and 63 of the 67 SICK questions, only because the model chose other search words. A lead of 6 questions is therefore no proof. The lists miss the limit, because general terms and similar things still get into them. A few of the "wrong" entries can also be argued about, e.g. whether a directive is a standard.

## 4. How it works

```mermaid
flowchart LR
    Q[Questions] --> P
    D[Documents] --> R[1 Read]
    R --> E[(Evidence)]
    E --> P[2 Propose]
    P --> C[3 Consolidate]
    C --> O[(Ontology draft)]
    O --> T[4 Test with the small model]
    T -->|suggested changes| O
    O --> W[5 Workshop with the customer]
    W -->|decisions| O
    O --> X[6 Release]
    X --> K[runic]
```

A project starts with 5 to 15 questions that the finished system must answer, e.g., "Which machines stand in a given room?". Each question is marked "must" or "should". If the customer has no list, the team writes a first version and confirms it in the workshop.

1. **Read.** Runewright splits each document into regions and stores each region as evidence.
2. **Propose.** The small model reads a sample of the evidence and names candidate types, relations and attributes.
3. **Consolidate.** The small model drafts the types from the project questions. Code checks the draft against all candidates and returns what does not fit. This repeats until the draft no longer improves.
4. **Test.** The target model extracts from a fixed test set with the draft. Code measures the result and searches the graph for gaps. The small model proposes corrections for the gaps, and code checks them.
5. **Workshop.** The customer confirms, renames, merges or rejects. Each decision is logged.
6. **Release.** Runewright freezes the version and exports it for runic.

The team can also correct single facts that the model found in the documents. These corrections are kept in their own file and applied again after each reading. Section 7 has the rules.

The steps are ordinary code that calls the model for single tasks. There is no agent that plans freely, because a fixed sequence can be repeated and resumed. Pydantic AI is used for the typed calls.

## 5. Reading the documents

### The evidence record

```python
class Evidence(BaseModel):
    id: str  # hash of document, region and reader version
    document_id: str
    page: int | None
    bbox: tuple[float, float, float, float] | None
    kind: Literal[
        "prose",
        "table",
        "column",
        "figure",
        "title_block",
        "parts_list",
        "room_label",
        "note",
    ]
    text: str  # what the model reads
    data: dict[str, Any]  # e.g. the column profile
    image: str | None  # path of the cropped picture
    reader: str  # tool, model and version
    checked: Literal["not_needed", "confirmed", "conflict", "open"]
```

Every type, relation and attribute in the ontology points to evidence. This lets the app show the passage or picture behind each item.

### Routing

Docling reads PDF, Office and image files and returns text, tables and pictures with their positions. runic already has an adapter for it. Excel and CSV files are read directly with Polars, because the profile needs typed cells. Pages with much line work and little running text go to the drawing readers. The model confirms the page class with one closed question, and a person can correct it in the document list.

### Preparing a document

The test with the manuals showed that these steps are needed. The model only names the product, and code does the rest.

- **Text quality.** A scan can contain text that was recognized badly. If too many words are unknown, the page is read again as a picture. The prototype does not do this yet.
- **Language.** Some manuals repeat the same text in ten languages. Runewright reads one language per document, but it keeps tables that show several languages in one cell.
- **Headers and footers.** They are removed from the passages and kept as notes, because they often hold the product name.
- **Subject.** The model reads the title page and the notes and names the thing that the document describes, e.g., a product or a policy, with other names for it. Every later call receives this name. "The device" in a passage then refers to the right product. The team confirms this list, because the model was wrong for 3 of 16 policies. If a document describes many products, the project file says so, and every fact must then name its own product.
- **Text boxes.** Word stores text boxes in any order. Runewright pairs them by their position on the rendered page, e.g., the name of a department with its duty.

### Prose

Text is cut into passages along headings and paragraphs. The model does not read all passages. Runewright takes batches of 50, spread over all documents, and stops when two batches in a row add no candidate that occurs in at least two documents. Rare types can be missed this way, so the test in section 8 reports the share of things that fit no type.

### Large tables

1. Code joins tables that continue over several pages, fills merged cells and finds the header. It also stores the caption and the section, because these often name the thing that the table is about.
2. The model decides the layout from the first cells. The choices are "one row per thing", "one column per thing" and "data sheet with name and value". Tables of the other two kinds are turned into the first form.
3. Code computes a profile for each column. It contains the header, five samples, the share of distinct and empty values, the units found, and other columns that contain the same values.
4. The model gives each column one role, which is identifier, name, measured value, category, reference, row number or note. It also names the thing that a row describes.
5. Code turns the answers into candidates. A row becomes a type, a measured value becomes an attribute with a unit, and a reference becomes a relation. If a cell becomes a thing of its own, its name includes the header of the column.

The number of model calls depends on the number of tables and not on the number of rows. The mapping is saved with the ontology, so runic can later load all rows without a model.

The model does not always choose the same mapping, and wrong mappings caused all clear errors in the sample of section 3. The prototype asks three times and takes the most frequent answer. In the app, a person confirms the mapping once, and it is then fixed.

**One product in each column.** Data sheets often list the properties in the rows and the products in the columns. In the STULZ handbook, such tables hold most of the facts. They are read in this way:

- Code finds the products in the header by the form of their names, e.g. SRK50ZS-WF. The model says which type the products have and what each row means.
- Every cell becomes one value with its unit. It is linked to the product of its column, and its name has the property and the product.
- A merged cell counts for all columns that it covers on the page.
- If values stand under no header, code cannot tell their product. Such a row is left out, and the value stays in the text only. A missing value is better than a wrong one.
- Fields that contain only numbers, e.g. correction factors for temperature and length, are not loaded into the graph. The text search still finds them.

The reader also needs some steps for the page itself. It turns the text of rotated drawing pages, repeats the header when a table continues, and reads a table of dots as "yes" for each marked pair.

The SICK manuals contain only small tables with up to 42 rows, so the model saw the first nine rows of a table and no column profile. Very large tables with thousands of rows were only tested with the invented data of test 2.

One rule comes from test 2. If a text column has few distinct values, Runewright does not decide between "name" and "category" but asks the team.

### Mechanical drawings

1. If the PDF contains text, code reads the text with its position. The vision model is only needed for scans.
2. Code and the model locate the title block, the parts list and the notes. Each region is cropped and enlarged before it is read.
3. The title block is read into a fixed set of fields, e.g., drawing number and revision. Missing fields stay empty.
4. The parts list is treated as a table. Each position becomes a part of the assembly that the drawing shows.
5. Every title block value needs a second source. This can be the text in the PDF, the file name, a drawing list, or a second reading at another size. If the values differ, the record is marked as a conflict and a person decides.

Dimensions and tolerance frames are kept as notes. They do not become types.

The manuals contain dimension drawings without a title block. For such drawings, Runewright reads the caption and the numbered legend below the picture. In the test, this linked drawings to the product or accessory that they show.

### Building and floor plans

1. Text and positions are read as for mechanical drawings.
2. Room labels are split into number, name and area. Code does this with patterns that the team confirms once per plan style.
3. Building and storey come from the title block.
4. The result is the containment of building, storey and room.

Machines are linked to rooms through tables or text where possible, e.g., through a pump list with a room column. A tag that is only printed near a room label is stored as an open item for a person to confirm. If the customer can supply an IFC file, a later version should read that instead, because it already contains the structure.

### Starter vocabularies

Runewright ships two small vocabularies that a project can switch on. The first covers machines and drawings. The second covers buildings and uses the terms of the [Building Topology Ontology](https://w3id.org/bot), which defines storeys, spaces and elements. Starter types are marked as such and disappear if no evidence supports them.

## 6. From evidence to ontology

### Proposing candidates

For prose, the model lists the things named in a passage, a short general term for each, and the relations between them. Each result includes an exact quote. Code discards results whose quote does not occur in the passage.

### Drafting the types

1. The model writes four drafts with 7 to 12 types each. It sees the project questions and a list of the most frequent candidates.
2. The model assigns every candidate to one type of each draft or to "Other". This is a closed question.
3. Code scores each draft. The score is the product of three shares, which are the things that fit a type, the repeated names that always get the same type, and the "must" questions that the types cover. The best draft wins.
4. Code lists the leftovers and the types that were confused, and the model repairs the draft. This repeats up to three times, and a repair is kept only if the score rises.
5. The model answers short questions about the key and the attributes of each type. It then drafts the relations and the question paths from the pairs of types that occur together in the documents.
6. If the structure check fails, the model receives the error message and corrects the draft. The check also refuses a type without any relation, a relation that no path uses, and an attribute with a name that runic already uses, e.g., "description".

One type is marked as `main`. It is the type of the thing that one document describes, e.g., Device or Policy.

Each question that needs a judgment shows the passages. In the second test, one question asked whether a name means the same thing in two documents, but it did not show the passages. The model refused to answer, and the draft failed.

### Comparing doubtful pairs

Two types that the test often confuses are compared directly. The model answers one question per pair, once in each order.

```python
class SameKind(BaseModel):
    answer: Literal[
        "same", "a_is_a_kind_of_b", "b_is_a_kind_of_a", "different", "unsure"
    ]
    quote_a: str
    quote_b: str
```

If both answers agree, code suggests the change. If they differ, the pair becomes a question for the team or the workshop. This step is only meant for a few pairs, because it does not reduce a long list of terms.

Code corrects the direction of a relation if only the opposite direction is allowed, e.g., when the model names the component first in "has component".

### Rules for the shape of the draft

Code applies these rules and records which rule was used:

| Situation | Result |
|---|---|
| A value with a physical unit that belongs to a property found in most documents | Attribute |
| Many properties that each occur in only a few documents | One general type, e.g. Specification, with the attributes value and condition |
| A name that is only unique inside another thing, e.g. terminal Q1 | Type that is marked with `within` |
| A value that is the key of another table | Own type and a relation |
| Few fixed values and no attributes of their own | Attribute with a value list |
| A thing with its own attributes or relations | Own type |
| Two types with the same relations and attributes | Suggestion to merge |
| A type that no question needs and fewer than three documents support | Suggestion to drop |

The draft should have 5 to 12 types, as the runic documentation recommends. Runewright warns above 15 types or 20 relations. The hierarchy has at most two levels.

Support is counted in documents. Otherwise one table with 5,000 rows would outweigh all other sources.

## 7. The ontology file

The ontology is one YAML file under version control. A complete example is in [`pump-station.ontology.yaml`](../examples/pump-station.ontology.yaml). This is one type and one relation from it:

```yaml
types:
  - id: t01
    name: Equipment
    label: {en: Machine, de: Maschine}
    definition: A machine, or a frame that carries machines, with its own tag number.
    not: A part inside a machine is a Component.
    examples: [gearbox GB-7, test bench TB-4]
    key: tag
    attributes:
      - {name: tag, type: text}
      - {name: nominal_pressure, type: number, unit: bar}
    status: agreed

relations:
  - id: r03
    name: LOCATED_IN
    label: {en: stands in, de: steht in}
    pairs: [[Equipment, Room], [Room, Storey], [Storey, Building]]
    definition: The source is inside the target.
    status: agreed

metadata:
  - {name: customer, type: text, applies_to: [document, passage]}
  - {name: cost_center, type: text, applies_to: [thing]}
  - {name: checked_by, type: text, applies_to: [relation]}

content: {chunk_size: 1200, before: 1, after: 1, language: en}
```

- `id` never changes. Runewright can therefore tell a renamed type from a new one and write the correct migration.
- `name` is used by the model and the graph. `label` is what the customer sees.
- `not` names the type that is most often confused with this one.
- `key` is the attribute that identifies a thing, e.g., the tag number.
- `within` names the type inside which a name is unique. Terminal Q1 of one product and terminal Q1 of another product then stay two nodes.
- `pattern` is for names with a fixed form, e.g., norm numbers. Code finds these names in tables without the model.
- `paths` belongs to each project question. It lists the ways through the graph that can answer it. Most questions need several paths.
- `main` belongs to the whole file. It names the type of the thing that one document describes.
- `attributes` are values that the documents state. A type can have them, and a relation can have them too, e.g. the number of pieces of a part in a machine.
- `metadata` are values that your project knows and that no document states, e.g. the customer. `applies_to` says whether a field belongs to documents, passages, things or relations. runic now says `chunk` for a passage, and both words are accepted. The model never sees these fields.
- `document_relation` is an optional field of a relation. It says that the relation is also one between the documents with the names of its two ends, and it is `replaces`, `annex_of`, `amends`, `drops` or `references`. runic 0.11.0 and older refuse a file with it.
- `content` says how passages are cut, how much text is shown around a hit, and the language of the word search.

runic reads this file directly, see R1 and R22 in section 11. It accepts `runic-ontology/1` as the name of the format, and also the older name `runewright/1`.

The second example, [`sick-manuals.ontology.yaml`](../examples/sick-manuals.ontology.yaml), was produced from the manuals and uses all of these fields. The other two examples are the ontologies for the policies and for the STULZ manuals.

Three more files belong to each version. `evidence.jsonl` links items to their sources, `decisions.jsonl` holds the workshop log, and `tables.yaml` holds the table mappings. A fourth file, `corrections.jsonl`, belongs to the whole project and is described below. The positions of the nodes on screen are stored separately, so moving a node does not create a new version.

### What the model sees

Code compiles the file into a short text and a JSON schema. The text lists the types with definition and one example, the allowed relations, and the attributes. For the pump station this is 406 tokens of text and 239 tokens of schema. For the larger ontology from the manuals it is 1,296 and 313 tokens.

The compiler follows rules that suit small models:

- Every field is required, and lists are closed where possible.
- There is always a way out, which is the type "Other" or the answer "unsure".
- Each result contains an exact quote.
- The nesting is at most two levels deep.
- Examples never come from the test set.

[`compile_ontology.py`](../probes/compile_ontology.py) is a working version. It validates the file, compiles the text and the schema, and creates the runic classes. I loaded these classes into runic and stored and read a typed node with them.

### Facts corrected by hand

A person who works with the graph will find single facts that are missing or wrong. Runewright never edits the result of a reading, because the next reading creates a new one. It stores each correction as an entry in `corrections.jsonl`. The graph is always built in two steps. First come the facts from the documents, and then the corrections in the order in which they were made.

This entry adds the relation that was missing for the test question in section 3:

```json
{
  "id": "c0012", "date": "2026-12-26", "by": "user-07",
  "action": "add", "kind": "relation",
  "old": null,
  "new": {
    "relation": "r08",
    "from": {"type": "t12", "name": "prüfen, ob alle Sensoren ordnungsgemäß montiert sind"},
    "to": {"type": "t07", "name": "Diskrepanzfehler", "within": "Sicherheits-Auswertemodul"}
  },
  "source": {
    "document": "im0077949", "page": 33, "record": "im0077949-8191bc188b70",
    "before": "Bei Auftreten eines Diskrepanzfehlers",
    "quote": "muss zuerst geprüft werden, ob alle Sensoren ordnungsgemäß montiert sind",
    "after": "Durch anschließendes Betätigen"
  },
  "reason": "This check must come before the reset."
}
```

`r08` is the relation RESOLVES_FAULT, `t12` is the type Procedure and `t07` is the type Fault.

There are seven actions:

| Action | When a person uses it |
|---|---|
| `add` | A thing or a relation is missing. |
| `change` | A name, a type, a value or one end of a relation is wrong. |
| `remove` | The fact is wrong. |
| `confirm` | The fact is right. |
| `merge` | Two things in the graph are the same thing. |
| `keep_apart` | Two things have the same name, but they are different things. |
| `withdraw` | An earlier entry was wrong. |

These rules apply to the entries:

- Nobody edits or deletes an entry. A person who wants to take back a saved entry adds a new one with `withdraw`. The only exception is the deletion of a document, see section 13.
- `old` and `new` contain the whole fact and not only the difference. Code can then write the fact again even if no new reading finds it.
- Types and relations are stored with their ids, so renaming them does not change an entry.
- `source` contains the quote and up to 40 characters before and after it. The id of an evidence record is different after each change of the reader, and the quote is then used to find the place again.
- A fact without a source is allowed, e.g., something that the customer said in a meeting. The app marks it and counts it before a release. An answer that uses it says that a person added it.
- A release notes the id of the last entry that belongs to it, so the team can build an older version again.
- If two people correct the same fact, the second one sees the first correction before saving.

**Finding the fact again.** After each reading, code goes through the entries. It uses the source of an entry to find the place in the document, and then it looks for the fact in this order:

1. A fact has the same key. Code applies the correction.
2. A fact at this place has the same names and the same relation, but another type or owner. Code applies the correction and uses the type and the owner from the entry.
3. A fact at this place is only similar. Code does not decide this, because similar names can mean different things, e.g., "LIMIT 2" and "LIMIT 1/2". The question goes into the list "To decide", and the answer becomes a new entry, so the question does not come back.
4. No fact fits. If the entry adds, changes or confirms something, code writes the fact from the entry. If the entry removes something, nothing has to be done, and the entry stays for the next reading.

An entry without a source has no place in a document, so only steps 1 and 4 apply to it.

A corrected fact therefore depends on the text and not on the reading. As long as a question from step 3 is open, the fact of the person stays in the graph. A fact that is similar to a removed one is held back.

**Changed values.** If a new reading has the old value again, the value of the person stays and nobody is asked. If a new reading has a third value, the value of the person also stays, but the difference goes into the list "To decide".

**New version of a document.** If the quote is still in the text, the correction stays valid. If the quote is gone, the entry goes into the list "To decide". Until then the fact is not part of a release, because a missing value is better than a wrong one.

**New version of the ontology.** The result depends on the kind of change:

| Change | Result for the corrected facts |
|---|---|
| A type or a relation gets a new name. | Nothing changes. |
| Two types are merged. | The facts get the type that is noted in `decisions.jsonl`. |
| A type is split. | A person chooses the new type for each fact. |
| A type or a relation is removed, or a pair is no longer allowed. | The facts stay in the file but not in the graph. Their number is shown before the release. |

A person can also draw a relation between two types that the ontology does not allow. The app then offers to add this pair to the ontology. The fact is held back until the decision is in `decisions.jsonl`.

### Things with the same name

A document can use one name for several things. Code cannot know whether two of them are the same thing, so a person decides. When a person adds a relation to a thing, the app shows all other things in the document with the same name and offers to compare them. The example in section 3 only worked after this step. The app does not put every pair into the list "To decide", because the three test graphs have 2,405 pairs.

The answer is stored with `merge` or with `keep_apart`. This entry joins the two faults from the example:

```json
{
  "id": "c0013", "date": "2026-12-26", "by": "user-07",
  "action": "merge", "kind": "thing",
  "old": [
    {
      "type": "t07", "name": "Diskrepanzfehler", "within": "UE410 Safeguard Detector Box",
      "source": {
        "document": "im0077949", "page": 32, "record": "im0077949-a08231073ef8",
        "before": "um ein Objekt zu detektieren, dann",
        "quote": "wird ein Diskrepanzfehler ausgelöst",
        "after": ". 2. Gleichzeitigkeit verletzt"
      }
    },
    {
      "type": "t07", "name": "Diskrepanzfehler", "within": "Sicherheits-Auswertemodul",
      "source": {
        "document": "im0077949", "page": 33, "record": "im0077949-8191bc188b70",
        "before": "Löschen eines Diskrepanzfehlers",
        "quote": "Bei Auftreten eines Diskrepanzfehlers",
        "after": "muss zuerst geprüft werden, ob alle"
      }
    }
  ],
  "new": {"type": "t07", "name": "Diskrepanzfehler", "within": "UE410 Safeguard Detector Box"},
  "reason": "Both pages describe the same fault."
}
```

`old` contains both things, each with its own source. With `merge`, `new` contains the thing that stays. With `keep_apart`, `new` is `null`.

**What stays after joining.** The person chooses which of the two things stays. The app suggests the one with more sources. These rules apply to the joined thing:

| Part | Rule |
|---|---|
| Type and owner | They come from the thing that stays. |
| Name | It comes from the thing that stays. If the other thing is written differently, its name becomes an alias. |
| Value and other attributes | They come from the thing that stays. If the thing that stays has no value for an attribute, the value of the other thing is used. |
| Sources | All sources of both things are kept. |
| Relations | All relations of both things are kept. If both have the same relation, it becomes one relation with all sources. |
| Relations that do not fit | A relation is left out if the ontology does not allow it for the type that stays, or if it connects the two joined things. The ingestion report lists it. |

Before saving, the app shows which value is dropped and how many relations are left out. If the two values differ, the app suggests keeping the things apart.

If a person withdraws the entry, code builds the graph without it. Both things are then back with their own values, sources and relations. A correction that was made after joining belongs to the thing that stayed, and the app shows such corrections before the entry is withdrawn.

**What `keep_apart` does.** The entry does not change the graph. It only stores the answer. The app then does not ask again about these two things, even after a new reading. If a person later wants to join them, the app shows the entry, and the person has to withdraw it first.

**More than two things.** A decision applies to the joined thing as a whole. If A and B are joined and C is different from B, then C is also different from A, and the app does not ask about A and C.

**After a new reading.** Code looks for each of the two things separately. It uses the key first and then the quote. If several things with this name are on the page, code takes the one whose quote fits this thing better than the other one. There are four cases:

- Both things are found. Code applies the entry.
- Only one thing is found. With `merge`, it gets the type, the owner and the attributes of the thing that stays. With `keep_apart`, nothing has to be done.
- No thing is found. Nothing has to be done, and the entry stays for the next reading.
- One thing is missing, and code cannot tell whether another thing with this name has taken its place. The question goes into the list "To decide".

## 8. Testing with the small model

### The test set

The team picks 60 to 100 evidence records from all kinds of documents and marks the things and relations in them. The workbench prefills the marks, and a person corrects them. Half of the set is used to improve the ontology. The other half is only used to confirm an improvement. A half that was used to confirm several versions is no longer independent, so the team marks 15 new records before a release.

The team also writes at least 30 questions with known answers. At least a third of them should need several documents. The structure of an ontology can be valid while the graph still gives wrong answers. These questions show such errors.

### Measures

Each test runs three times with the target model, because results vary between runs. The limits are my starting values and should be adjusted after phase 0.

| Measure | Meaning | Limit |
|---|---|---|
| Same type | Share of mentions that get the most common type of their thing | at least 95% |
| Split things | Nodes per thing | at most 1.05 |
| Allowed relations | Share of relations that fit an allowed pair | at least 95% |
| Exact quotes | Share of quotes found in the text | at least 98% |
| Other | Share of things that fit no type | at most 10% |
| Found and correct | Recall and precision against the marked test set | no drop of more than 2 points between versions |
| Found in a passage | Share of marked things that are found, where each passage counts the same | at least 90% |
| Things without a relation | Share of things in the graph that no relation reaches | at most 15% |
| Lost values | Values that the model or a table gives for a type without a matching attribute | list for the team |
| Questions | Share of "must" questions with a valid path through the ontology | 100% |
| Answers | Share of "must" questions that runic answers correctly from the temporary graph | no drop between versions |
| Gain over text search | Difference between graph and text together and the text search alone, on the same questions | reported for every project |

The comparison with the marked test set is needed because the other measures can look good while the model finds less. In test 1 the closed list reduced the relations from about 36 to 23 per run, and I did not check how many of the missing ones were useful.

The limits apply to the graph without the corrections made by hand. With the corrections, the graph would look better than the model is. Runewright answers the test questions a second time with the corrections and shows both results. A corrected fact can also become a mark in the test set after a person has checked it there.

### Suggested changes

| What the test shows | Suggestion |
|---|---|
| Two types are often confused | Merge them, or make one the parent of the other |
| One type is confused with many others | Rewrite its definition |
| Many things of type "Other" with similar names | Add a type |
| Values with units appear as things | Add an attribute |
| A relation often has the wrong direction | Rename it so that the direction is clear |
| Many things of one type have no relation | Add a relation, or drop the type |
| Values are lost for a type | Add an attribute |
| Many things are found in only some of the runs | Read each passage twice and join the results |
| People correct the same kind of error several times | Rewrite the definition of the type or relation |

In the prototype, the script `refine.py` does this step:

1. Code writes a list of the gaps, e.g., "Procedure and Device stand in the same passage 75 times, but no relation connects them".
2. The small model reads the list three times and proposes changes from a closed list, e.g., "add a pair to a relation".
3. Code keeps only the changes that lead to a valid ontology, and it adds every allowed pair to the path of a question.
4. All changes go into the decision log with the note "small model". The team can remove each one.

The prototype applies all changes at once. The product should apply one change at a time to a copy, repeat the test and keep the change only if the confirming half improves. It stops after three rounds. It never changes an item that the customer has agreed to. In that case the suggestion becomes a question for the next workshop.

The small model did not find everything. It never proposed the type Prohibition, although three of its four first drafts had such a type. The workshop therefore also looks at types that only some of the drafts have.

## 9. Models and profiles

| Task | Cloud profile | Local profile |
|---|---|---|
| Classify pages and columns, compare candidates | Haiku 5.5 | Gemma 4 E4B |
| Extract from passages | Haiku 5.5 | Gemma 4 26B A4B or Inkling 2 Mini |
| Read cropped regions of scans | Haiku 5.5 | Gemma 4 with a high image budget |
| Embeddings | hosted or local model | bge-m3 |
| Write definitions for the draft | Haiku 5.5, or a larger model if the project allows it | Gemma 4 26B A4B |

- The profile is fixed when the project is created. In the local profile, the app only accepts model addresses from a list set by the administrator, so document content cannot reach a hosted model by mistake.
- The test must run with the model that will later run in runic. Changing the model means running the test again.
- Inkling 2 Mini needs at least 18 GB of memory and 32 GB is recommended according to [LM Studio](https://lmstudio.ai/models/inkling-2-mini). A Mac with 24 GB is tight.
- Haiku 5.5 rejects changed sampling settings such as temperature, so the calls leave them out. Enum values are compared without regard to upper and lower case, because [the documentation](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/earlier-models) does not guarantee the case.
- Pydantic AI selects the way structured output is requested for each provider. Code validates each answer in any case, and an invalid answer is retried once and then marked as failed.

A first draft with 500 passages, 2,000 comparison calls and three test rounds with 100 records needs about 3,400 calls. At the price from test 1 this is about $1.90. Customer passages are longer than my test sentences, so the cost will be higher. For the five manuals, the proposals, the draft and one reading of all 508 records cost about $1.60. The speed of the local profile is not measured.

## 10. The app

This section says what the app has to do. The [UI spec](ui-spec.md) describes each screen with its actions, its data and the rights of the people. The [design system](design-system.md) defines the colors, texts and components.

### Workbench for your team

```text
+----------------+--------------------------------------+---------------------+
| Documents      |  Graph                               | Equipment           |
|  142 read      |                                      | Machine / Maschine  |
|  6 conflicts   |   (Component)--PART_OF-->(Equipment) |                     |
|                |        |                    |        | Definition          |
| To decide  12  |     MADE_OF            LOCATED_IN    | Attributes          |
|  merge?     4  |        v                    v        | Confused with       |
|  type?      5  |   (Material)              (Room)     |   Component   3%    |
|  title?     3  |                                      | Evidence  14 docs   |
+----------------+--------------------------------------+---------------------+
| Version 0.3   Same type 97%   Allowed 99%   Other 6%   Questions 4 of 4     |
+-----------------------------------------------------------------------------+
```

- The graph has two views. The first view shows the types and their relations, and with at most 15 types it stays readable on one screen. The second view shows the single things on one page of a document.
- A solid line means agreed, and a dashed line means proposed. The size of a node shows how many things of this type were found. The color shows the top level type.
- Selecting a node or a relation shows its data and its evidence, and a person can edit the data there. Evidence opens the original page with the region marked.
- In the second view, a person can add, change, remove and confirm single facts. The person can also compare two things with the same name, and then join them or keep them apart. Each fact is marked as found by the model, checked, or added by a person. Section 7 has the rules for these corrections.
- The list "To decide" is sorted by the number of test results that a decision affects. It also contains the corrections that no longer fit clearly after a new reading.
- Nodes keep their positions, so people find them again in the next meeting.
- Two versions can be compared. New, changed and removed items are marked.

### Workshop view for the customer

This view shows the same ontology in the language of the customer. It hides technical names, scores and model settings. The moderator from your team works through one question at a time.

```text
+--------------------------------------------+--------------------------------+
|  Is a skid a machine?                      |                                |
|                                            |     (Part)                     |
|  "Skid S-200 was delivered in March."      |        | is part of            |
|   Delivery report, page 3                  |        v                       |
|  "P-101 is mounted on skid S-200."         |    (Machine) - stands in ->    |
|   Manual, page 12                          |                     (Room)     |
|                                            |                                |
|  [Yes, same kind]  [No, different]         |                                |
|  [One is a kind of the other]  [Later]     |  Decided 14   Open 5   Later 2 |
+--------------------------------------------+--------------------------------+
```

There are five kinds of questions:

| Question | Result in the ontology |
|---|---|
| Are these the same kind of thing? | Merge, keep both, or set a parent |
| What do you call this? | Label and synonyms |
| Is this sentence true? "A machine stands in a room." | Agree to, change or reject a relation |
| Do you need this? | Keep or drop a type, linked to a project question |
| Can a machine stand in more than one room? | Note on how many are allowed |

Before a decision is saved, the view shows its effect, e.g., "Two types become one, and 14 examples move". Each log entry holds the question, the answer, the names of the people present, the evidence shown and the resulting change. A later decision can reverse an earlier one, but the log keeps both.

After the workshop, the test runs again with the new version. If a customer decision makes extraction worse, the team sees this with numbers. It can then keep the two terms as labels and use one type in the graph.

### Shared link

The link shows one fixed version in the workshop view without any buttons that change it. It expires after 14 days unless the team sets another date, and the team can revoke it. Quotes and pictures from documents are hidden by default.

### Technology

The app uses Reflex and appkit-mantine like your other projects. mail-archive already has a Cytoscape component with its own JSX file and a Python module that computes elements, style and layout. Runewright should reuse this design. Ontology editing needs one more event for drawing a relation between two nodes. A list view with the same actions is needed too, because the circles of Cytoscape cannot be used with the keyboard. The [UI spec](ui-spec.md#graph) has the details.

## 11. Changes in runic

The first version of this section put the ontology into runic and left the search as it was. The tests show that this order is wrong. The graph holds only a part of the documents, and the full text search of runic finds almost nothing for a whole question. The search is therefore repaired first. This also helps every runic user who has no ontology.

The numbers R1 to R18 have the same meaning as before. R19 to R23 are new.

**State of the work.** All changes from R1 to R23 are written and tested in the branch `feature/rag-ontology-graph` of runic. They are not merged and not released. The description for users is in the page `docs/rag/ontology-file.md` of that branch, and the decisions are ADR-019 to ADR-025 in the runic concept. Section 3 has the measured results. Only FalkorDB was tested.

### Order of the steps

| Step | Changes | What you get | Needs an ontology file |
|---|---|---|---|
| A. Search | R14, R15, R12, R19, R21 | The passages that contain the answer, with the text around them | no |
| B. Extraction | R1, R2, R3, R9, R11, R22 | The model applies the ontology, and a changed ontology has an effect | yes, except for R9 |
| C. Graph | R4, R5, R6, R7, R16, R17, R18, R20 | Typed things and relations with all their sources and metadata, a report of what was left out, and corrections by hand that are kept | yes, except for R7 and R16 |
| D. Tables | R8 | Values from large tables without a model | yes |
| E. Answers | R10, R13, R23 | Facts that fit the question, complete lists and counts | yes |

Each step can be released alone. If there is only time for one step, it should be step A.

### The changes

| No. | Change | Main place | What the tests showed before the change |
|---|---|---|---|
| R14 | Repair the full text search. Signs are removed, any word may match, and hits are sorted by score before the list is cut | `rag/store.py`, `rag/text.py` | 180 of 181 questions found nothing |
| R15 | Search the passages directly and sort the best 200 again with BM25. Every mode does this, also `auto` | `rag/adapters/passages.py`, `rag/services/retrieval.py` | 147 of 181 questions found with 30 passages, and 97 through things |
| R12 | If a question names no document, every document first gets its own best hits | `rag/adapters/passages.py` | Questions about several documents went from at most half to 26 of 30 |
| R1 | `Ontology.from_file()` with definitions, attributes, keys and allowed relations | `rag/ontology_file.py`, `rag/ontology.py` | The ontology held only type names |
| R2 | The extractor receives the ontology, uses the compiled text and schema, and can answer "Other" | `rag/adapters/ontology_extraction.py` | 6 relation names in place of 21 to 24 in test 1 |
| R3 | The cache key includes the hash of the ontology, the prompt version and the model | `rag/services/ingestion.py` | A changed ontology had no effect |
| R9 | Anthropic as a provider | `rag/config.py`, `rag/adapters/_llm.py` | Settings allowed only `openai` and `ollama` |
| R11 | The extractor receives the subject of the document and its other names, or the note that the document describes many products | `rag/ports.py`, `rag/services/ingestion.py` | Most passages say "the device" |
| R4 | The writer sets the label of the type, the attributes and the aliases | `rag/facts.py`, `rag/content_store.py` | Typed fields stayed empty |
| R5 | One edge type per relation, e.g. `LOCATED_IN`. Expansion goes in both directions, only along chosen relations and with a limit | `rag/content_store.py`, `rag/list_store.py` | Up to 1,253 relations per question. 6 of 74 question paths go against the direction of a relation |
| R6 | The key of a node uses its key attribute, its top level type and, for types with `within`, its owner. With an ontology file, nothing is joined by similarity. Without one, names with digits are not | `rag/facts.py`, `rag/adapters/resolution.py` | 172 names with two types, 627 names that differ in one character |
| R7 | Each relation keeps the list of its source passages, and answers quote the source of the relation | `rag/content_store.py`, `rag/domain.py` | 573 relations with several sources. A shared node brought in a passage about another product |
| R16 | Passages know their document, heading, page and kind. A document can be replaced or removed | `rag/content.py`, `rag/content_store.py` | Facts without document and heading were misread. runic had no way to remove a document |
| R17 | The ingestion report lists what was left out, and it can print a random sample | `rag/services/ingestion.py`, `rag/facts.py` | Dropped relations appeared only in the debug log. A wrong table value was only found in a sample |
| R18 | `apply_corrections()` writes the corrections of the team into the graph after each ingestion | `rag/corrections.py`, `rag/services/corrections.py` | A new ingestion writes a removed fact again and overwrites a changed type or description |
| R8 | `ingest_rows()` loads tables with a saved mapping and no model, also tables with one product in each column. Values without a clear column are left out and reported | `rag/tables.py` | 4,530 values from tables in the STULZ manuals |
| R10 | Retrieval picks types and relations from the ontology and expands only along them | `rag/adapters/questions.py`, `rag/services/lists.py` | Graph and text answered 173 of 181 questions, text alone 163 |
| R13 | A list mode that collects every thing of the chosen types, compares exact values and counts in code | `rag/services/lists.py`, `rag/list_store.py` | 31 of 36 lists complete, and 25 to 27 with text search. Counting only lists with at most 10% wrong entries, it is 24 and 25 to 27 |
| R19 | A content layer that is always written. Documents, sections, pages and passages are nodes, passages have an embedding and an edge to the next one, and every thing leads to its passages | `rag/content.py`, `rag/models.py`, `rag/gaps.py` | runic knew only passages without their place |
| R20 | Metadata on documents, passages, things and relations. A search can filter by the metadata of a document | `rag/ontology_file.py`, `rag/models.py` | There was no place for a value such as the customer |
| R21 | The best hits are shown with the passages before and after them, and on request with their page or section | `rag/passages.py`, `rag/services/retrieval.py` | See "Test of the content layer" in section 3 |
| R22 | A generator turns the ontology file into a Python package with classes, migration, output format and pipeline | `rag/generate.py`, `rag/__main__.py` | The classes had to be written by hand |
| R23 | If a question asks which documents fit, the model decides about each document by its best passages | `rag/services/lists.py` | The first version in runic answered 22 of 30 questions about several documents |

The generator needed one change outside of the Graph RAG part. Two packages can now have classes with the same name, e.g. `Equipment`. The OGM of runic then uses the class from the same package.

### Step A in detail

Every search looks at the passages in two ways and joins both results by rank.

- **Words (R14).** runic takes the words of the question without signs and stop words and searches each word alone. A rare word counts more than a common one. The best 200 passages are then sorted with BM25. An earlier version sent all words in one search and used the score of FalkorDB. This score was different from run to run, so the same question did not always get the same passages.
- **Meaning (R15).** runic already stored a vector for each passage but never searched it. Now it does. It uses the embedding model that the project has already set for runic.
- **Each document first (R12).** If a question names no document, every document gets its best hit first. A question that names a document is not changed.
- **Number of passages.** With an ontology file, the model gets 20 passages and at most 60 facts. The settings are `top_passages` and `max_facts`.
- **Word endings.** BM25 compares the first seven letters of each word. A compound word such as "Hochdruckstörung" is still not found by the word "Störung", but often by the vector.
- **Language.** `content.language` sets the language of the word index. In the tests, a German index was equal or slightly better than one without a language.

**The content layer (R19).** runic writes these nodes for each document, also without an ontology file:

```text
ContentDocument -HAS_SECTION-> ContentSection -HAS_CHUNK-> Chunk
ContentDocument -HAS_PAGE----> ContentPage ----HAS_CHUNK-> Chunk
Chunk -NEXT_CHUNK-> Chunk
Chunk -MENTIONS-> every thing that was read in it, with the quote
```

`Chunk` is the passage with its text and its embedding. A document without pages has no `ContentPage`, and a passage before the first heading belongs directly to the document. Each relation between two things lists the ids of its passages in `sources`. A search can therefore start with the text and go to the graph, or start with a thing and go to its text. `rag.find_gaps()` counts things, relations and passages that lack such a connection. In all three sets it found none.

**Text around a hit (R21).** The three best hits are shown with the passage before and the passage after them. A project can also show the whole page or the whole section. The settings are `context_hits`, `context_before`, `context_after`, `context_page` and `context_section`. All shown passages stand in the order of the document, with its title and the headings above them.

Simple questions can use this without the graph. The mode `passages` needs no model call before the answer.

### Steps B to E in detail

These are the main parts of the domain and the ports:

```python
class Chunk(BaseModel):  # R16, new fields have defaults
    id: str
    text: str
    seq: int
    source: str
    title: str = ""  # the name of the document, shown in answers
    headings: tuple[str, ...] = ()  # the headings above the passage
    page: int | None = None
    kind: str = "text"  # or "table", "figure"
    language: str | None = None


class Subject(BaseModel):  # R11, the type is `main` in the ontology file
    name: str
    aliases: tuple[str, ...] = ()
    many: bool = False  # the document describes many products


class SubjectExtractor(Protocol):  # R2 and R11, optional port next to Extractor
    def extract_about(self, chunk: Chunk, subject: Subject) -> Extraction: ...
```

`ExtractedEntity` and `ExtractedRelation` have the new fields `attributes` and `quote`.

This is how a relation is written with all its sources, and how the expansion reads it:

```cypher
MATCH (s:Entity {canonical_key: $src}), (d:Entity {canonical_key: $dst})
MERGE (s)-[r:LOCATED_IN]->(d)
SET r.sources = CASE WHEN $chunk IN coalesce(r.sources, []) THEN r.sources
                     ELSE coalesce(r.sources, []) + $chunk END
```

```cypher
MATCH (s:Entity)-[r:LOCATED_IN|PART_OF]-(t:Entity)
WHERE s.canonical_key IN $keys
WITH s, r, t ORDER BY size(r.sources) DESC
WITH s, collect({name: t.name, relation: type(r), sources: r.sources})[..$most] AS facts
UNWIND facts AS f
RETURN f.name, f.relation, f.sources
```

The script [`runic_changes.py`](../probes/runic_changes.py) runs these statements, the list query of R13 and the removal of a document on an embedded FalkorDB. All of them work there. I did not test other databases.

- **Metadata (R20).** There are three kinds of values on a node or an edge. The first kind are attributes, which the documents state. The second kind are the metadata of the project, which are named in the ontology file and given with the document or in a table. The third kind is set by runic for each thing and relation. These are `method` (model, table, pattern or person), `model`, `ontology_version`, `review`, `created_at` and `updated_at`. Metadata of a document are copied to its passages if the file says so, and a search can then use only the passages of one customer.
- **Safe edge types.** Cypher does not accept an edge type as a parameter, so its name becomes part of the query text. runic may only use names from the ontology that match `^[A-Z][A-Z0-9_]{1,47}$`. It must never use a name that comes from the model.
- **Identity (R6).** Building, storey and room share the top level type "Place", so a thing that is typed once as storey and once as room stays one node. If two things have the same name but different top level types or different owners, both stay in the graph. With an ontology file, runic joins two things only if they have the same key, or if a person has joined them with `merge`. It never joins them because their names are similar. Without an ontology file, runic still joins similar names, but not if they contain digits. SRK50ZS-WF and SRK50ZSX-WF therefore stay apart in both cases.
- **Removing a document (R16).** runic deletes the passages of the document and takes them out of the source lists. It then deletes relations without a source and things that no passage mentions. `ingest_document()` does this first if the document is already in the graph.
- **Report (R17).** Every item that the model or a table gives is either written or listed with a reason. The reasons are a forbidden pair, a missing end of a relation, the type "Other", a value without a clear column, a value of the wrong kind, and a quote that is not in the text. `report.sample(24)` prints random facts with document and page, so that a person can compare them with the original.
- **Corrections (R18).** The project calls `apply_corrections()` after it has loaded or removed documents. runic then applies the rules from section 7. Each thing and relation from a correction gets the id of its entry. This id also counts as a source, so R16 does not delete a fact that no passage mentions. If an entry was taken back or is no longer in the file, runic removes the facts that only have this source. With `merge`, runic moves the sources and the relations to the thing that stays. With `keep_apart`, it does nothing. The file that is exported for runic has no ids of people. The call returns its own report with the number of applied entries, the open questions, and the documents that must be read again.
- **Existing users.** `Ontology.from_types([...])` keeps working. Without an ontology file, runic writes `RELATES_TO` as before and calls the old `Extractor`. Step A changes the results of existing projects. The page `docs/upgrading.md` in runic lists what to check.
- **Existing graphs.** runic does not convert an old graph into a typed graph. The new keys and labels need a new ingestion.
- **Other databases.** The runic documentation says that Apache AGE does not support several edge types in one pattern. AGE also stores only one label for each node, so a thing there has the label `Entity` and its type in the property `type`. I did not run the typed graph on any database other than FalkorDB.

**The generator (R22).** This command turns the ontology file into a Python package:

```bash
python -m runic.rag generate ontology.yaml pump_graph
```

| File | Content |
|---|---|
| `models.py` | A class for each type and each relation, with typed fields for attributes and metadata |
| `extraction.py` | The text about the ontology that the model reads, and the format of its answer |
| `pipeline.py` | `create()`, which returns the finished ingestion and search |
| `versions/` | Migrations for the indexes. A changed ontology adds another one |
| `ontology.yaml`, `ontology.lock.json` | A copy of the file, and the hashes from which the package was built |
| `custom.py` | Code of the project. The generator writes it once and never changes it |

The generator does not change the graph itself. With `--check` it writes nothing and only says whether the package still fits the file, so a CI job can use it. Text from the ontology file is always written as a checked string, so it can never run as code. The four packages in [`examples/generated`](../examples/generated) come from this command. The package is optional, because `Ontology.from_file()` builds the same classes when the program starts. It helps people who want to write typed queries in their editor.

This is how a project uses it without the package:

```python
ontology = Ontology.from_file("pump-station.ontology.yaml")
rag = GraphRAG.with_defaults(ontology=ontology)
rag.bootstrap_schema()

rag.ingest_rows("pumps.xlsx", mapping="tables.yaml")
report = rag.ingest_document(
    "manual.pdf", subject=Subject(name="P-101"), metadata={"customer": "Pump Works"}
)
rag.apply_corrections("corrections.jsonl")
print(report.left_out)
print(report.sample(24))

rag.query("Which machines stand in hall 3?")
rag.query("List all pumps with a nominal pressure of 16 bar.", mode="list")
rag.query("How often is the seal checked?", only={"customer": "Pump Works"})
rag.remove_document("manual.pdf")
```

With an ontology file, these changes replace the decisions ADR-006 and ADR-007 in the runic concept, which chose fixed types and free relations. The new decisions are ADR-019 to ADR-025.

### How a question is answered

1. **Plan.** The small model gets the question, the closed lists of types and relations, and the titles of the documents. It says whether the question asks for a fact, a complete list or a count, and it picks the types and relations that fit. It also gives search words, e.g. in the other language of the documents. This replaces the English word list in `auto`.
2. **Passages.** runic searches the passages with the question and with the words of the plan, and it joins both results by rank. If the question names no document, each document first gets its own best hit (R12). Otherwise one long document can fill the whole context.
3. **Start.** Code searches the question for the names and aliases of things. Names of two to five characters count if they have letters and digits.
4. **Facts.** runic follows only the chosen relations. It sorts the facts by how well they fit the question before it cuts them off at `max_facts`. In the first version, they were cut without an order, and some answers were lost.
5. **Lists and counts (R13).** For these questions, code collects every thing of the chosen types and compares exact values. The model chooses the fitting lines twice, once in each order, and joins two spellings of one thing. It then reads 30 passages and adds what the graph does not have. Code counts the lines. If more than 400 things have the right type, a word search sorts them first.
6. **Final check of a list.** The model names entries that are general terms, things of another kind, or repetitions. It does this in both orders, and only entries that it names twice are moved to the part "Not certain". They are not deleted, because the model is sometimes wrong.
7. **Questions about documents (R23).** If the question asks which documents or devices fit, the model reads the best passages of each document and decides about each one.
8. **Answer.** The model gets the passages and the facts in two separate blocks. Each entry shows the name of its document and the heading above it. A list is written by code and not by the model.

### When a change is finished

Every change has a test in runic that failed before the change. The table shows the limit for each change and what I measured. The numbers for R15, R10 and R13 come from the three sets of documents.

| No. | The change is finished when | Result |
|---|---|---|
| R14 | "SRK50ZS-WF", "UE410-SD: LED blinkt" and "IP 65/67" find their passages without an error, and the same question always gets the same passages. | reached |
| R15 | At least 145 of the 181 questions have their answer in 30 passages, without a model. | reached, 169 with 20 passages |
| R12 | A question without a document name returns at least one passage of every document that has a hit. | reached |
| R1 | The four example files load, and a file with an unknown type in a pair is rejected with a message that names the error. | reached |
| R2 | Test 1 gives at most 6 relation names, and at least 95% of the relations are allowed. | reached, 6 names and 64 of 64 relations |
| R3 | A changed definition leads to a new model call. The same ontology leads to none. | reached |
| R9 | Test 1 runs with Haiku through runic. | partly. runic built the prompts and read the answers, but the calls went through the `claude` command. The call with an API key was not tested. |
| R11 | In a passage that says "the device", the relation starts at the subject. In a document with many products, no fact starts at the document. | reached |
| R4 | A query for the label `Equipment` with a nominal pressure above 10 bar finds the right pump. | reached |
| R5 | A search that starts at a hall finds the machines in it, and no returned relation has a type that was not chosen. | reached |
| R6 | Terminal Q1 of two products gives two nodes. SRK50ZS-WF and SRK50ZSX-WF stay two nodes even if their embeddings are equal. The same is true for two faults with the same name and different owners. | reached |
| R7 | A relation that two documents confirm has both sources. | reached |
| R16 | After a new version of a document, no passage and no fact comes only from the old version. | reached |
| R17 | Every extracted item is either written at its passage or listed in the report. | reached for all 19,627 things and 13,620 relations of the three sets |
| R18 | A document is read again without the cache and the corrections are applied. A removed fact is then still missing, a changed value is still the value of the person, and an added relation is in the graph exactly once. Two joined things are one node with the sources of both. | reached |
| R8 | A table with 5,000 rows is loaded without a model call, and a value under a damaged header is in the report and not in the graph. | reached with an invented table |
| R10 | Graph and text together answer at least 173 of the 181 questions. | reached, 176 |
| R13 | At least 31 of the 36 lists are complete, more than 27 of these have at most 10% wrong entries, and every count is equal to the number of lines. | **missed.** 29 lists are complete, and 31 together with the entries under "Not certain". 21 of the complete lists have at most 10% wrong entries. Every count is equal to the number of lines. |
| R19 | In every graph, each thing and each relation leads to a passage, and each passage to its document. A second ingestion changes nothing. | reached, no gaps in the three sets |
| R20 | Metadata of a document are on its passages, and a search with a filter returns only passages with this value. | reached |
| R21 | A hit is shown with its neighbors, its page or its section, each text only once. | reached |
| R22 | The generated package runs, and its classes, indexes and output format are the same as those of `Ontology.from_file()`. A second run changes nothing. | reached for the four example files |
| R23 | At least 26 of the 30 questions about several documents are answered. | reached, 28 |

The three sets of questions contain texts of customers and manufacturers, so they stay out of the runic repository. The tests in runic use an invented pump station. Runewright runs the large sets on a local machine with `prototype/run_runic.py`. I used the same questions to find errors in the new code, so the numbers for R15, R10, R13 and R23 are too good. New questions must confirm them. The "must" questions of a project with their expected answers are also the golden set that the runic evaluation needs.

### Changing an ontology that is in use

`runewright diff` compares two versions by `id` and creates a runic migration. A renamed type changes a label. A renamed relation is written as a new edge, and the old edge is deleted afterwards. A merge moves the edges to one node. A new type or a split needs a new extraction, but only for chunks that mention the affected types. The corrections made by hand are applied again after the migration. Section 7 lists what happens to them.

## 12. Architecture

```mermaid
flowchart TB
    subgraph app[runewright-ui]
        WB[Workbench]
        WS[Workshop view]
        SL[Shared link]
    end
    subgraph core[runewright-core]
        RD[reading]
        PR[proposing]
        CO[consolidating]
        ON[ontology]
        TE[testing]
        CR[correcting]
        EX[exporting]
    end
    CLI[runewright-cli] --> core
    app --> core
    RD --> DOC[Docling, Polars]
    core --> LLM[Pydantic AI: Haiku, Gemma 4, Inkling 2 Mini]
    core --> DB[(SQLite or PostgreSQL)]
    TE --> RU[runic with a temporary graph]
    CR --> RU
    EX --> RU
```

```text
runewright/
  components/runewright-core/src/runewright/
    ontology/        file format, checks, compiler, diff
    reading/         routing, prose, tables, drawings, plans
    proposing/       candidate extraction
    consolidating/   grouping, comparisons, shape rules
    testing/         test set, measures, suggestions
    correcting/      corrections by hand, finding facts again
    exporting/       runic, OWL
    models/          profiles, calls, cache
  components/runewright-cli/src/runewright_cli/
  components/runewright-ui/src/runewright_ui/
    workbench/  workshop/  sharing/  graph_canvas/  and others, see the UI spec
  app/               starts the app and connects the packages
  examples/  probes/  spec/
```

- `runewright-core` has no user interface. `runewright-cli` runs it from the command line, so data scientists can use it in notebooks and pipelines.
- Each folder in the core is one feature with its own models and its own access to storage. `ontology` depends on none of the others.
- Evidence, runs, test results, decisions and corrections are stored through appkit-commons in SQLite or PostgreSQL. The files `decisions.jsonl` and `corrections.jsonl` are exports of the same entries. Pictures are files. Each test run gets its own temporary FalkorDB graph.
- Each model call is stored under a hash of model, prompt version and input. A stopped run continues where it ended, and an unchanged document is not read again.
- The project started from your `project-kit-template` with the Reflex option. The template expects packages in `components/`.

The commands follow the steps:

```text
runewright new pump-station --profile local
runewright read ./documents
runewright propose
runewright test --runs 3
runewright serve
runewright release 1.0.0
runewright export runic --out ./ontology
python -m runic.rag generate ./ontology/ontology.yaml pump_graph
```

The last command belongs to runic and not to Runewright. The export only copies the ontology file, the table mappings and the corrections, because runic reads all three directly.

OWL export is useful when a customer already works with OWL tools. It is written directly from the file and is not needed for runic.

## 13. Privacy and security

- **Text in documents is data.** A document can contain sentences that look like instructions. Calls that read documents have no tools, and their answers must fit the schema. A manipulated document can cause wrong candidates, but it cannot start any action. A person reviews each candidate before it is agreed.
- **Local profile.** Docling, the language model, the embeddings and the database run on your own machines.
- **Cloud profile.** The project page states which provider receives document content. Creating the project requires a confirmation that the customer agreed to this.
- **Names of people.** Policies and contracts contain names of people. Each project decides whether they may enter the graph. A definition in the ontology is not enough, because two names were still found in the second test. Code must check the names before they are written. This also applies to facts that a person adds by hand.
- **Corrections.** `corrections.jsonl` contains quotes from the documents and an id for each person of your team. The names of these people are only in the user table of the app.
- **Shared links.** The link contains a random token, and the database stores only its hash. Each access is logged. The link never shows corrections or the people who made them.
- **Deletion.** Deleting a project removes documents, pictures, evidence, cached answers and temporary graphs. Deleting a single document also deletes the corrections that have no other source. The released ontology can be kept, but its examples and quotes can be removed first. The production graph in runic needs R16 for this. After that, `rag.remove_document()` removes a document with all facts that only it supports.

## 14. Risks and untested parts

| Risk or open point | How we deal with it |
|---|---|
| Gemma 4 and Inkling 2 Mini were not tested, because no local model server is installed on this machine. | Phase 0 repeats test 1 with both. |
| Title blocks, parts lists and floor plans were not tested, because none of the documents contain any that the prototype can read. The STULZ manuals have drawings with dimensions, and only their text and tables were used. The published results come from other models. | Phase 0 measures title blocks and room labels on customer files. |
| Tables with one product in each column were tested in one set of documents. It has 134 tables with up to 104 rows, and 33 of them have this form. Tables with thousands of rows were not tested. | Phase 0 uses documents with such tables. |
| A table with a damaged header can put a value on the wrong product. One of 24 checked values was wrong. | Code leaves out values without a clear column. A person checks a random sample of values before each release, because test questions did not show the error. |
| The gain over a plain text search is small or zero for questions about single facts. | Each project measures it on its own questions before anyone promises a gain to the customer. |
| Lists from the graph contain related things that do not belong to the answer. Of 24 lists, 20 were complete, but only 15 of these had at most 10% wrong entries. | The answer shows each entry with its source, so a person can remove it. A stricter choice by the model must be tested with new questions. |
| The gain over a good text search is also not shown for lists and counts. In the fourth test, the text search was even better on the six questions that were asked only once. Reading the full text was the best way for the first two sets. | Each project compares the three ways on its own questions. The next test needs a set of documents that does not fit into one call, and questions about what several documents have in common. |
| Pictures in Word files were not read, e.g. a process diagram and screenshots. | The vision model reads them in phase 5. |
| The same thing in German and English stays two nodes. | The names are joined in the workbench. This part is not built. |
| I marked the test passages, wrote the questions and made the decisions of the workshop myself. | A domain expert checks both before the numbers are used for a decision. |
| One reading misses 3% to 29% of the marked things, depending on the group of passages. | A second reading finds more. The team uses the test questions to decide whether it is worth the cost. |
| It is not tested whether a decision model such as Jev can remove wrong things when several readings are joined. | [Decision models](decision-models.md) has the analysis and a test. A vote between the readings needs no new model and is tested first. |
| Tables are mapped wrongly, e.g. checklists. | A person confirms each mapping before the rows are loaded. |
| Scanned pages with bad text lead to damaged names and lost tables. | The text quality check sends such pages to the vision model. This part is not built. |
| Types depend partly on chance. The second discovery of the manuals gave a valid ontology again, but not exactly the same types. | The workshop sees the types that only some of the drafts have. |
| Docling was not tested. The prototype reads PDF files with PyMuPDF. | Phase 2 compares both on the same manuals. |
| A closed relation list may lose useful relations. | Recall against the marked test set decides. |
| The vector search was only tested with a small model of the operating system, because no other embedding model is installed on this machine. | Phase 1 repeats the check with the embedding model of the project. The result should be equal or better. |
| The new search and the lists were measured only on small sets with up to 1,065 passages, only on FalkorDB, and with questions that I already knew. | Phase 1 repeats the check with new questions and with a set of at least 200 documents. |
| Finding the right passage does not yet mean a right answer. | Each step in section 11 is also measured with answers, and not only with found passages. |
| Lists still have too many wrong entries. 21 of 36 lists were complete and had at most 10% wrong entries, and the limit is more than 27. | Each entry shows its document and its quote, and doubtful entries stand in their own part. A person must check a list before it is used for a decision. |
| A list needs 8 to 12 model calls on average, because the model reads all things of a type twice. | The mode `passages` answers simple questions with one call. The setting `max_listed` limits the number of things. |
| Neo4j, Memgraph, RelateDB, ArcadeDB, Apache AGE and Neptune were not tested with typed graphs, because no database server ran on this machine. | The tests of runic run on these databases before the branch is merged. |
| Corrections by hand were only simulated, and only with relations that the model had found. | Phase 3 repeats the check with the corrections of your team and at least three new readings. |
| Only 26 cases show whether two things with the same name are found again after a new reading. | Phase 3 counts how often a person has to decide about the same pair again. |
| In the check, a person had to decide about 9% of the corrected relations after a new reading. | A passage is only read again if its text, the ontology, the prompt or the model has changed. Phase 3 measures how much work remains. |
| The sample may miss rare types. | The share of "Other" on all documents is reported before release. |
| The customer wants a distinction that the model cannot make. | Keep it as a label or attribute, or decide it by a rule on the key. |
| The word "Runewright" is used by a few small GitHub projects. It was free on PyPI and npm on 25 December 2026. | Check trademarks before a public release. |

## 15. Build plan

Each phase ends with something you can use and a condition for going on. The test comes before the automatic proposals, because it measures whether the proposals are good.

**Phase 0. Check with customer documents.** Collect 20 to 30 documents from one project, with at least five large tables, five mechanical drawings and five plans. Mark 60 records by hand. Run the prototype with Haiku 5.5, Gemma 4 and Inkling 2 Mini. It only calls Haiku today, so the local models need a second call function. The tests in section 3 cover the part of this phase that concerns Haiku, prose and tables of normal size.
Go on if at least one cloud and one local model reach the limits for "same type" and "allowed relations". If title blocks or room labels are read correctly in less than 80% of cases, every value from a drawing needs a person to confirm it.

**Phase 1. Search, ontology file and test.** The changes R1 to R23 in runic are already written. First, run the tests of runic on the other databases, review the branch and release it. Then measure it with the embedding model of the project, with new questions and with a set of at least 200 documents. Build `ontology`, `models` and `testing` in Runewright.
Done when runic finds the passages for at least 80% of the new questions, and when a hand-written ontology can be tested from the command line and used by the released version of runic.

**Phase 2. Prose and tables.** Build `reading` for prose and tables, `proposing` and `consolidating`. The graph and the tables in runic are already written.
The prototype shows the order of the steps, the prompts and the rules for tables. The product needs new code with tests.
Done when Runewright creates a draft for the phase 0 documents, every "must" question has a valid path, and at least 80% of the test questions are answered correctly after the decisions of the team. The table rows are loaded without a model, and a person has compared a random sample of 24 facts with the documents.

**Phase 3. Workbench.** Build the graph, the evidence view, the list of decisions and the comparison of versions. Build `correcting` in Runewright. It writes the file that R18 in runic applies. These are the steps U7 and U8 of the [UI spec](ui-spec.md#9-build-plan).
Done when the team can turn a draft into a tested version without editing the file by hand, and when each of its corrections is still in the graph or in the list "To decide" after three new readings.

**Phase 4. Workshop.** Build the workshop view, the log, the shared link, the release and the migration. Improve the lists in runic until they reach the limit of R13 with new questions. The screens are the steps U9 and U10 of the [UI spec](ui-spec.md#9-build-plan).
Done after one workshop with a customer, with all decisions in the log, a migrated graph and a comparison of three searches on the same questions. These are the passages alone (the mode `passages`), the hybrid mode of runic 0.8.0, and the search with all steps. If the graph does not bring more correct answers or better lists than the passages alone, the team tells the customer so.

**Phase 5. Drawings and plans.** Build the readers for title blocks, parts lists and room labels, with the second source check.
Done when conflicts are shown to a person and the accuracy from phase 0 is reached or exceeded.

The app does not have to wait for phase 3. The steps U1 to U4 of the [UI spec](ui-spec.md#9-build-plan) need nothing from the core, so they can begin now with the results of the prototype. The steps U5 and U6 belong to phase 2.

Phases 3 and 5 can run in parallel after phase 2. If phase 0 shows that most of the content is in drawings, phase 5 should come before phase 3.

## 16. Decisions

| No. | Decision | Rejected alternative |
|---|---|---|
| D1 | The ontology is a file with stable ids. | Keeping it only in a database, which makes review and version control harder. |
| D2 | A fixed sequence with single model calls. | A free agent, which is harder to repeat and to run on small models. |
| D3 | Test with the target model before release. | Judging the ontology only by reading it. |
| D4 | Closed relations with allowed pairs. | Free relation names, which gave 21 to 24 names for ten sentences. |
| D5 | At most two levels of hierarchy. | A deep hierarchy, which gives the model more types to confuse. |
| D6 | Tables through column profiles. | Sending rows to the model, where the cost grows with the table. |
| D7 | Text from drawings, no symbols. | Full drawing understanding, which published tests do not support today. |
| D8 | YAML as the main format, with OWL as an export. | OWL as the main format, which is harder to read and edit for people who do not know it. |
| D9 | Reflex and Cytoscape. | A separate frontend, which would add a second technology to your projects. |
| D10 | Changes go into runic itself. | A private extractor in Runewright, which would test something other than what runs later. |
| D11 | Types are drafted from the project questions and checked against the documents. | Merging all candidate terms in pairs, which left 67 of 70 terms. |
| D12 | One general type for technical data when properties are many and rare. | One attribute per property, which would have meant 80 attributes. |
| D13 | An ontology is released only if test questions are answered correctly from the graph. | Structure checks alone, which the first draft passed with 32 of 53 correct answers. |
| D14 | Answers use the graph and the text together. | The graph alone, which answered 10 to 12 of the 16 last questions. Both together answered 14 to 16. |
| D15 | Each customer or topic gets its own ontology. | One ontology for all documents, which would mix devices and policies in one list of types. |
| D16 | Lists and counts have their own step, in which code collects and counts. | The graph search for single facts, which cuts the facts off at a limit and lets the model count. |
| D17 | Code reads tables with one product in each column and creates one value for each cell. | The mapping of the first tests, which stored the products of such a table but not their values. |
| D18 | A value without a clear column is left out. | Guessing the column from the position, which gave a wrong height limit for several devices. |
| D19 | The search of runic is repaired before the ontology is added to it. | The ontology first, as in the first version of this plan. It improves a graph that cannot answer without the passages. |
| D20 | Passages are searched directly and get their own share of the context. | Passages only through things, which found 97 in place of 147 questions, or one joined list, which found 140. |
| D21 | Names with digits are never joined by similarity. | One limit for all names, which could join two devices that differ in one letter. |
| D22 | Everything that is not written is reported with a reason. | A note in the debug log, which nobody reads before a wrong answer appears. |
| D23 | Corrections by hand are kept in their own file and applied after each reading. | Changing the graph directly, where the next reading overwrites the change. |
| D24 | A corrected fact is found again by its key, or by its names on the same page. A person decides about similar facts. | The key alone, which found 59% of the relations again. |
| D25 | The limits of the tests apply to the graph without corrections. | One result with corrections, which would hide the errors of the model. |
| D26 | A person decides whether two things with the same name are the same, and both answers are stored. | Joining them by code. In the tests, the values differed in 283 of 411 pairs. |
| D27 | The screens get their data through interfaces, so their first steps can use the results of the prototype. | Building the app after the core, where the team sees the first screen only in phase 3. |
| D28 | The passages with their place in the document are always written, also without an ontology. | Writing them only on request. A graph without text cannot answer details, and adding the text later needs a new ingestion. |
| D29 | Values from documents (attributes), values of the project (metadata) and values set by runic are kept apart. | One list of fields, where nobody can tell what a document has stated. |
| D30 | The generator is part of runic and reads the ontology file directly. | A generator in Runewright, which would have to follow every change of the classes in runic. |
| D31 | The generated package is optional. | Only generated code, which every small project would have to build and check in. |
| D32 | The generator never changes `custom.py`. | Marked parts in the generated files, which are easy to break. |
| D33 | Passages have 1,200 characters, and the model gets 20 of them. | Longer passages. With 2,400 characters and the same length of context, 139 in place of 169 questions were found. |
| D34 | Doubtful entries of a list are shown in their own part. | Deleting them. In a test, this removed right entries from 16 of 33 lists. |

## Sources

Papers and model pages are linked in the text. Further sources:

- [Pydantic AI output modes](https://ai.pydantic.dev/output/)
- [Gemma 4 model card](https://ai.google.dev/gemma/docs/core/model_card_4)
- [Haiku 5.5 overview](https://platform.claude.com/docs/en/models/haiku-5-5/overview)
- [Inkling 2 Mini on OpenRouter](https://openrouter.ai/thinkingmachines/inkling-2-mini)
- [AutoOntic source code](https://github.com/screemix/AutoOntic)
- [FalkorDB full text index](https://github.com/falkordb/docs/blob/main/cypher/indexing/fulltext-index.mdx), for the signs, the language and the stop words
- runic 0.8.0 source code, `docs/rag/ontologies.md` and `docs/rag/evaluation.md`, read on 25 and 26 December 2026
