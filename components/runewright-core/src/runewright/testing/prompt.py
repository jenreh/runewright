"""What the model reads for one passage. Runic asks, so a test shows what it gets."""

from runic.rag import Subject as RunicSubject
from runic.rag.extraction import ontology_extractor as runic
from runic.rag.extraction.read_chunk import chunk_prompt

from runewright.evidence import Evidence
from runewright.ontology import Ontology
from runewright.testing.domain import Subject


def instructions(ontology: Ontology, subject: Subject) -> str:
    """Return the task for a passage of a document about *subject*."""
    names = {
        a.name for t in ontology.usable_types() for a in ontology.attributes_of(t.name)
    }
    on_relations = any(r.attributes for r in ontology.usable_relations())
    values = None
    if names == {"value"}:
        values = "one"
    elif names or on_relations:
        values = "many"
    return runic.instructions(
        ontology.card(),
        main_type=ontology.main_type(),
        subject=RunicSubject(
            name=subject.name, aliases=tuple(subject.aliases), many=subject.many
        ),
        values=values,
    )


def passage(record: Evidence) -> str:
    """Return the passage, which the text inside it cannot close."""
    return chunk_prompt(record.section, record.text)
