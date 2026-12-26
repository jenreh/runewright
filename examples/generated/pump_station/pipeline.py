# Generated from pump-station.ontology.yaml, version 0.3.0. Do not edit. Run the generator again after a change of the ontology.
"""Connects the ontology with the ingestion and the hybrid search of runic."""
from __future__ import annotations

from typing import Any

import contentgraph as content

from . import custom, models

SPEC = content.Spec(
    name='pump-station',
    version='0.3.0',
    hash='f454740f05f21086e852b17ebb4f1f946f865eee561af5530e618ac9f023a651',
    main=None,
    types={
        'Equipment': {
            'parent': None,
            'key': 'tag',
            'within': None,
            'attributes': {'tag': 'text', 'nominal_pressure': 'number', 'max_flow': 'number'},
        },
        'Component': {
            'parent': None,
            'key': None,
            'within': None,
            'attributes': {'diameter': 'number', 'minimum_life': 'number'},
        },
        'Material': {
            'parent': None,
            'key': 'number',
            'within': None,
            'attributes': {'number': 'text', 'tensile_strength': 'number'},
        },
        'Building': {'parent': 'Place', 'key': None, 'within': None, 'attributes': {}},
        'Storey': {'parent': 'Place', 'key': None, 'within': None, 'attributes': {}},
        'Room': {
            'parent': 'Place',
            'key': 'number',
            'within': None,
            'attributes': {'number': 'text', 'floor_area': 'number'},
        },
        'Document': {
            'parent': None,
            'key': 'number',
            'within': None,
            'attributes': {'number': 'text', 'revision': 'text'},
        },
        'Standard': {'parent': None, 'key': 'number', 'within': None, 'attributes': {'number': 'text'}},
    },
    relations={
        'PART_OF': {'pairs': [['Component', 'Equipment'], ['Equipment', 'Equipment']], 'attributes': {}},
        'DRIVEN_BY': {'pairs': [['Equipment', 'Equipment']], 'attributes': {}},
        'LOCATED_IN': {'pairs': [['Equipment', 'Room'], ['Room', 'Storey'], ['Storey', 'Building']], 'attributes': {}},
        'MADE_OF': {'pairs': [['Component', 'Material'], ['Equipment', 'Material']], 'attributes': {}},
        'SHOWN_IN': {'pairs': [['Component', 'Document'], ['Equipment', 'Document']], 'attributes': {}},
        'MUST_MEET': {'pairs': [['Component', 'Standard'], ['Equipment', 'Standard']], 'attributes': {}},
    },
    metadata=[],
    content={'chunk_size': 1200, 'before': 1, 'after': 1, 'language': None},
)


def create(driver: Any, *, embedder: content.Embedder, extractor: content.Extractor, **options: Any) -> content.GraphPipeline:
    """The pipeline that reads documents into the graph. Run the migration first."""
    pipeline = content.GraphPipeline(driver, SPEC, models.ALL, embedder=embedder, extractor=extractor, **options)
    pipeline.bootstrap()
    return custom.adjust(pipeline)


def search(pipeline: content.GraphPipeline) -> content.HybridSearch:
    """Hybrid search over passages, their neighbors and the graph."""
    return content.HybridSearch(pipeline)
