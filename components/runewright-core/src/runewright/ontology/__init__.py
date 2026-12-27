"""The ontology file: its format, checks and what a model reads of it."""

from runewright.ontology.compile import output_model
from runewright.ontology.diff import Change, diff_ontologies
from runewright.ontology.domain import (
    Attribute,
    ContentRules,
    EntityType,
    MetadataField,
    Ontology,
    Question,
    RelationType,
)
from runewright.ontology.findings import Finding, find_problems
from runewright.ontology.repositories import OntologyError, load_ontology
