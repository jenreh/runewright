# Generated from majorel-policies.ontology.yaml, version 0.3.0. Do not edit. Run the generator again after a change of the ontology.
"""Connects the ontology with the ingestion and the hybrid search of runic."""
from __future__ import annotations

from typing import Any

import contentgraph as content

from . import custom, models

SPEC = content.Spec(
    name='majorel-policies',
    version='0.3.0',
    hash='845f4936a7ea18c98d8b3e9143d6f4c56a834919730ffd72e4810e427989642d',
    main='Policy',
    types={
        'Company': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Department': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Employee': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Location': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Policy': {
            'parent': None,
            'key': None,
            'within': None,
            'attributes': {
                'provision_text': 'text',
                'provision_description': 'text',
                'section_number': 'text',
                'item_number': 'text',
            },
        },
        'Law': {'parent': None, 'key': None, 'within': None, 'attributes': {'item_number': 'text'}},
        'Process': {'parent': None, 'key': None, 'within': None, 'attributes': {'guidance_text': 'text'}},
        'System': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Benefit': {
            'parent': None,
            'key': None,
            'within': None,
            'attributes': {'explanation': 'text', 'coverage_description': 'text', 'item_number': 'text'},
        },
        'Limit': {
            'parent': None,
            'key': None,
            'within': 'Policy',
            'attributes': {'value': 'text', 'condition': 'text', 'explanation': 'text'},
        },
        'Risk': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'ServiceProvider': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Prohibition': {'parent': None, 'key': None, 'within': None, 'attributes': {'condition': 'text'}},
    },
    relations={
        'APPLIES_TO': {
            'pairs': [
                ['Policy', 'Employee'],
                ['Policy', 'Location'],
                ['Policy', 'Company'],
                ['Law', 'Employee'],
                ['Policy', 'Department'],
            ],
            'attributes': {},
        },
        'IS_RESPONSIBLE_FOR': {'pairs': [['Department', 'Policy'], ['Employee', 'Policy']], 'attributes': {}},
        'APPROVES': {
            'pairs': [
                ['Department', 'Benefit'],
                ['Department', 'Process'],
                ['Employee', 'Process'],
                ['Employee', 'Benefit'],
            ],
            'attributes': {},
        },
        'LIMITED_BY': {'pairs': [['Benefit', 'Limit'], ['Law', 'Limit'], ['Policy', 'Limit']], 'attributes': {}},
        'COVERS_COSTS': {
            'pairs': [['Company', 'Benefit'], ['ServiceProvider', 'Benefit'], ['Department', 'Benefit']],
            'attributes': {},
        },
        'RECEIVES': {'pairs': [['Employee', 'Benefit']], 'attributes': {}},
        'PERFORMS': {'pairs': [['Employee', 'Process'], ['Department', 'Process']], 'attributes': {}},
        'HAS_STEP': {'pairs': [['Process', 'Process']], 'attributes': {}},
        'USES': {'pairs': [['Employee', 'System'], ['Process', 'System']], 'attributes': {}},
        'FORWARDED_TO': {'pairs': [['System', 'Department']], 'attributes': {}},
        'REFERS_TO': {'pairs': [['Policy', 'Law'], ['Policy', 'Policy'], ['Policy', 'System']], 'attributes': {}},
        'PROHIBITS': {'pairs': [['Policy', 'Prohibition']], 'attributes': {}},
        'PREVENTS': {'pairs': [['Policy', 'Risk']], 'attributes': {}},
        'CONSULTS': {'pairs': [['Employee', 'ServiceProvider'], ['Employee', 'Department']], 'attributes': {}},
        'CONTACTS': {'pairs': [['Employee', 'Department']], 'attributes': {}},
        'VALID_IN': {'pairs': [['Benefit', 'Location']], 'attributes': {}},
        'GRANTS': {'pairs': [['Law', 'Benefit']], 'attributes': {}},
        'PROVIDED_BY': {'pairs': [['Benefit', 'ServiceProvider']], 'attributes': {}},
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
