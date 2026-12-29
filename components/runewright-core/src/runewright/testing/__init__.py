"""Test an ontology with the small model, as in section 8 of the concept."""

from runewright.testing.domain import (
    Extraction,
    LostValue,
    Measure,
    Reading,
    ReadRelation,
    ReadThing,
    RefusedRelation,
    Report,
    Subject,
    Suggestion,
    TestSet,
    TestSetError,
)
from runewright.testing.measures import compare, measure
from runewright.testing.repositories import load_report, load_testset, save_report
from runewright.testing.rules import check_extraction
from runewright.testing.services import PassageReader, evaluate
from runewright.testing.suggestions import suggest
