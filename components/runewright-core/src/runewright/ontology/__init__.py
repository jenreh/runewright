"""The ontology file: its format, checks and what a model reads of it."""

from runewright.ontology.compile import output_model
from runewright.ontology.diff import Change, diff_ontologies
from runewright.ontology.domain import (
    Attribute,
    AttributeType,
    ContentRules,
    EntityType,
    MetadataField,
    Ontology,
    Question,
    RelationType,
    is_field_name,
    is_relation_name,
    is_reserved_field,
    is_type_name,
)
from runewright.ontology.findings import Finding, find_problems
from runewright.ontology.repositories import (
    OntologyError,
    dump_ontology,
    load_ontology,
)
