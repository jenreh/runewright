---
type: goals
sources: [spec/runewright-concept.md, prototype, app, components]
---

# Goals

Runewright reads a set of documents and proposes an [ontology](12-glossary.md#ontology) for them. A team edits the ontology, tests it with a small language model, and agrees on it with the customer. The result is one file that [runic](12-glossary.md#runic) loads to build a graph.

## Goals
<!-- section: goals -->

- A small model must apply the ontology in the same way every time. Each draft is therefore tested with the model that will use it later.
- Each entry in the ontology leads to the place in the documents where it was found.
- People decide what is in the ontology. The model only makes proposals.
- The documents can stay on your own computers. Each project uses either a cloud model or a local model.

The [concept](https://github.com/jenreh/runewright/blob/main/spec/runewright-concept.md) explains these goals and has the test results behind them.

## What works today

Most of the product does not exist yet.

| Part | State today |
|---|---|
| Web app | You can sign in, manage users, create projects, invite people to them, upload documents and look at them. The page `/design` shows the [design system](../development/design-system.md). The other pages of a project are not built yet. |
| Reading documents, drafting an ontology and testing it | Scripts in [`prototype`](https://github.com/jenreh/runewright/tree/main/prototype). This is research code without a user interface. |
| Package `runewright-core` and the command `runewright` | Planned |
| Workbench, workshop view and shared link | Described in the [UI spec](https://github.com/jenreh/runewright/blob/main/spec/ui-spec.md), but not built |
| Changes in runic | Written and tested in a branch of runic, but not released |

## Where to find more

- The [concept](https://github.com/jenreh/runewright/blob/main/spec/runewright-concept.md) describes the method, the ontology file and the build plan. Section 16 lists all decisions.
- The [UI spec](https://github.com/jenreh/runewright/blob/main/spec/ui-spec.md) describes the screens and the order in which we build them.
- The [design system](https://github.com/jenreh/runewright/blob/main/spec/design-system.md) defines how the screens look.
- The [lessons learned](https://github.com/jenreh/runewright/blob/main/LESSONS-LEARNED.md) help you if you build an ontology from documents yourself.
