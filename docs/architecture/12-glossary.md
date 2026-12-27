---
type: glossary
sources: [spec/runewright-concept.md, spec/ui-spec.md]
---

# Glossary

The examples come from the invented pump station in [`examples/pump-station.ontology.yaml`](https://github.com/jenreh/runewright/blob/main/examples/pump-station.ontology.yaml).

## Terms
<!-- section: terms -->

### Attribute

A value that the documents state about a thing or a relation, e.g., the nominal pressure of a machine.

### Correction

A single fact that a person changed, added or removed by hand. Corrections are kept when the documents are read again.

### Evidence

A piece of a document that Runewright has read, with its page and position. Each entry in the ontology leads to its evidence.

### Fact

A thing, an attribute with its value, or a relation that was found in a document or added by a person.

### Metadata

A value that your project knows and that no document states, e.g., the customer.

### Ontology

The list of the types of things that occur in the documents, their attributes, and the relations that are allowed between them.

### Passage

A part of a text with about 1,200 characters. The search finds passages, and an answer is written from them.

### Project question

A question that the finished system must answer, e.g., "Which machines stand in a given room?". A project starts with 5 to 15 of them.

### Relation

A connection between two things, e.g., a machine `LOCATED_IN` a room. The ontology says which types a relation can connect.

### runic

The Python library that stores the graph and searches in it. It loads the ontology file of Runewright.

### Target model

The small language model that uses the ontology in the finished system. Each draft is tested with this model.

### Thing

One object from the documents, e.g., the gearbox GB-7. Each thing has a type and is one node in the graph.

### Type

A kind of thing, e.g., Equipment or Room.

### Workshop

A meeting in which the customer confirms, renames, joins or rejects the entries of the ontology.
