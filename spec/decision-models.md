# Decision models for recognizing things and relations

Status: 28 December 2026. This document belongs to the [concept](runewright-concept.md). It uses stored results and published sources, and I made no new model calls for it.

## Answer

A decision model such as Jev would probably not improve the recognition much. Most things are lost because the reader does not name them, and a decision model cannot name anything. It could only check what several readings have found. A simple vote between the readings already does this without a new model, so a decision model first has to be better than the vote.

## What a decision model is

A decision model gets a text, a question and a fixed list of answers. It returns a probability for each answer and writes no text of its own. Jev from TypeSafe is a hosted model of this kind. Nimble from Bespoke Labs is an open one that runs on your own computer.

This analysis is about applying a finished ontology to passages. Drafting an ontology is only a side topic.

## What was measured in Runewright

Haiku 5.5 read 45 passages, 15 from each set of documents, on 27 December 2026. Each passage was read in three runs. One run joins two readings, and the second reading asks for what the first one missed. The marks were corrected on 28 December. The results are in the local folder `.runewright/real-test`, which is not in the repository. The first table comes from the files `test.log` of 28 December, 00:07.

| Measure | SICK | STULZ | Majorel | Limit |
|---|---|---|---|---|
| Same name, same type | 98.5% | 98.4% | 98.8% | at least 95% |
| Marked things found, per passage | 52.3% | 69.3% | 66.8% | at least 90% |
| Things without a relation | 28.1% | 25.1% | 35.0% | at most 15% |

I then compared the stored answers with the marks to see how the things were lost.

| Marked things | Count |
|---|---|
| Right in all three runs | 128 |
| Right in one or two runs | 63 |
| Never right, and not found under another type | 38 |
| Never right, but found under another type | 7 |
| All | 236 |

This shows three things:

- **The choice of the type is not the problem.** A perfect choice would add at most the 7 things in the fourth row.
- **38 things were never found under their marked names.** No checker can bring them back.
- **63 things depend on the run.** More readings find more of them, but they also bring more wrong things. A checker could help here.

### A vote as the simple alternative

The vote keeps a thing if at least two of the three runs found it. I calculated it from the same stored answers, once with the marks from before the correction and once with the corrected marks.

| Method | Found, old marks | Right, old marks | Found, corrected marks | Right, corrected marks |
|---|---|---|---|---|
| One run, as in the test today | 64.9% | 56.2% | 68.9% | 74.5% |
| All three runs joined | 78.8% | 44.7% | 80.9% | 59.0% |
| Vote, at least two of three runs | 67.2% | 66.5% | 71.6% | 88.0% |

"Found" is the share of the marked things that were found. "Right" is the share of the found things that are marked.

The vote is better than one run in both columns with both sets of marks. The size of the gain is not certain. The list for the correction only showed unmarked things that at least two runs had found, so the corrected marks favor the vote. The vote also needs three times as many calls as one run.

### What a checker would have to do

With the corrected marks, the three joined runs contain 324 things, and 191 of them are right. To equal the vote, a checker has to keep 169 of the 191 right things (88%) and remove 110 of the 133 others (83%).

The published result that comes closest to this task is 78.6% for Jev, see the next section. If a checker were right in 78.6% of the cases for both groups, it would keep 150 right and 28 wrong things. It would then find 64% of the marked things, and 84% of its things would be right. The vote is better in both. This is a calculation and not a test, because the published result comes from other texts.

### Relations

Nobody can measure a checker for relations yet. The three sets have only 59 marked relations, and nobody has reviewed the relations that the model found in addition. The share of right relations in the logs (15% to 39%) is therefore too low by an unknown amount.

In the earlier samples in section 3 of the concept, I checked 120 relations by hand. 105 were right, 9 were doubtful and 6 were wrong. If only 5% are wrong, a checker with 78.6% would flag about 243 of 1,000 relations, and only about 39 of these would be wrong. A checker must therefore never delete relations alone. Lesson 28 in [`LESSONS-LEARNED.md`](../LESSONS-LEARNED.md) describes the same problem for lists.

## What others have published

I found no source that tests the choice of entity types or relation types from an ontology. These results come closest:

| Result | Measured by | What follows |
|---|---|---|
| Jev 1.13.0 reached 78.6% when it decided whether a text supports a claim. Qwen3.8-27B reached 76.9% and Gemma 4 E4B 75.6%. The value is the average of the accuracy for "yes" and for "no". It was between 59.8% and 90.6% for the single sources. ([arXiv 2609.37647](https://arxiv.org/abs/2609.37647)) | University of Bonn and others | The lead over a small open language model is 3 points. No model from Anthropic was tested, so the comparison with Haiku is open. |
| A limit for the confidence was set on English texts so that 5% errors remain. On German and French texts, 7.8% to 12.4% remained. ([arXiv 2611.01370](https://arxiv.org/abs/2611.01370)) | Independent authors | A limit for German documents has to be set on German passages. |
| When Jev decided the clear cases and GPT-6 the others, the result was 0.9 points better than GPT-6 alone, at 41% of the cost. ([arXiv 2609.26550](https://arxiv.org/abs/2609.26550)) | Carnegie Mellon University | The confidence is useful for sorting. The task was to compare answers and not to read documents. |
| Jev found 14 of 93 cases in which two names mean the same thing. For names without a common number, it found 1 of 45 and a simple comparison of the names found 3. ([arXiv 2611.34870](https://arxiv.org/abs/2611.34870)) | One independent author | It is not a good choice for joining things with different names. |
| Nimble reached 83.4% and Jev 86.9% when they sorted German requests into groups. ([Ollama](https://ollama.com/library/nimble)) | Bespoke Labs, the maker of Nimble | This is the only German result that I found for a model that should fit into 24 GB of memory. |

I could not open an article on Towards Data Science about Jev for knowledge graphs, so it is not considered here.

## Where it could fit

| Step | Fits? | Reason |
|---|---|---|
| Reading a passage | no | The answer contains names and quotes, which a decision model cannot write. |
| Checking each found thing or relation | yes | One yes or no question per item, e.g. "Does the passage name this thing as a component?" |
| Asking whether two found things have a relation | perhaps | Both names are known, so the question is closed. This is the only place where a decision model could add something. I found no test of it. |
| Deciding whether two names mean the same thing | technically yes | runic has a place for it (`LlmTiebreaker`, off by default), but the published result is weak. |
| Drafting, e.g. sorting terms into types | partly | The questions are closed, but I did not check how often the answers are wrong today. |

Four points about the code:

- Pydantic AI 2.84 is already installed and supports local decision models through Ollama. For Jev it needs the package `typesafe-sdk`, which is not installed. No other framework is needed.
- `StructuredModel` stores only the answer. The confidence would have to be stored too.
- A yes or no question for each item is safer than a list with "none of these". TypeSafe says that such an option [may not work well](https://docs.typesafe.ai/primitives/choice.md) in many cases.
- A check has to run in runic, because runic fills the graph. If only the test in Runewright had it, the test would show better results than the graph has. The same is true for the vote.

## Cost and data protection

Cost is no reason for a change. In the prototype, one full reading of a set with Haiku cost up to $0.80 for SICK and $1.91 for STULZ. Jev costs [$0.042 per million input tokens](https://docs.typesafe.ai/models), but it would come on top of the reading.

Jev is not suitable for documents of customers for these reasons:

- TypeSafe says that its services are [primarily hosted in the United States](https://typesafe.ai/privacy). I found no EU region on the pages that I read.
- TypeSafe says that Jev is not trained on requests of customers. It does use what it learns from the use of its services to improve them.
- TypeSafe would be a new provider, so each customer would have to agree to it in addition to the present one.
- The local profile cannot use Jev at all, and every step has to work in both profiles. Only an open model such as Nimble fits this rule.

## A test that could prove this wrong

This test has not been run. It needs new passages, because all 45 marked passages have been used.

**Documents.** Nimble reads the passages of the three sets on a local computer. Jev reads only the invented documents about the cooling plant.

**Marks.** Claude marks the things in the new passages and about 200 relations as right or wrong before any checker answers. The list must also show things and relations that only one run found. Claude then writes the marks, the questions and the evaluation, which is a known weakness of all tests so far. A sample that a person checks would make the result stronger.

**Variants.** All variants use the same stored readings.

| Variant | Readings | Check |
|---|---|---|
| A | one run with two readings | none, as in the test today |
| B | three runs, joined | none |
| C | three runs | vote, at least two of three |
| D | three runs, joined | Haiku 5.5 answers yes or no for each item |
| E | three runs, joined | Nimble answers the same question |

For the documents about the cooling plant, Jev answers the same question too. This compares Jev with Nimble and Haiku, but only on invented texts.

**Limits, fixed before the run.** These are my proposal.

- A checker is worth adding if it finds at least 5 points more of the marked things than the vote, and if the share of right things is at most 2 points lower.
- A decision model is worth adding if it also beats Haiku with the same question. If both are equal, its confidence has to put the wrong items at the end of the list, so that a person can check them first.
- The limit for the confidence is set on German passages that are not used for the result.

**Needed first.** Nimble needs Ollama and a download of 9.3 GB. By its size, it should run on a Mac with 24 GB of memory, but I have not tried it. Jev needs an account and a key, which a person of the team has to create.

## Recommendation

1. **Now.** Test the vote on new marked passages. It needs no new model and no new provider. Then look for the reason why 38 things were never found, because this is the larger loss that no checker can repair.
2. **Next.** Run the test above if the vote is not enough. Begin with variant D, because Haiku is already in use. Add Nimble only after that.
3. **Leave.** Do not use a decision model for the choice of types or for joining names. Do not send documents of customers to Jev.
