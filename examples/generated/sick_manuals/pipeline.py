# Generated from sick-manuals.ontology.yaml, version 0.5.0. Do not edit. Run the generator again after a change of the ontology.
"""Connects the ontology with the ingestion and the hybrid search of runic."""
from __future__ import annotations

from typing import Any

import contentgraph as content

from . import custom, models

SPEC = content.Spec(
    name='sick-manuals',
    version='0.5.0',
    hash='749f3ddb6ec634f71842067a3ddc7d7ac4c27c154286c32eca7aff93e3731ac9',
    main=None,
    types={
        'Device': {
            'parent': None,
            'key': 'article_number',
            'within': None,
            'attributes': {'article_number': 'text', 'type_code': 'text'},
        },
        'Component': {'parent': None, 'key': None, 'within': 'Device', 'attributes': {}},
        'Accessory': {
            'parent': None,
            'key': 'article_number',
            'within': None,
            'attributes': {'article_number': 'text', 'type_code': 'text'},
        },
        'Standard': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Specification': {
            'parent': None,
            'key': None,
            'within': 'Device',
            'attributes': {'value': 'text', 'condition': 'text'},
        },
        'Interface': {
            'parent': None,
            'key': None,
            'within': 'Device',
            'attributes': {'terminal_designation': 'text', 'pin_number': 'text', 'signal': 'text', 'function': 'text'},
        },
        'Fault': {
            'parent': None,
            'key': None,
            'within': 'Device',
            'attributes': {
                'fault_or_malfunction': 'text',
                'possible_causes': 'text',
                'possible_measures': 'text',
                'led_state': 'text',
            },
        },
        'Indicator': {
            'parent': None,
            'key': None,
            'within': 'Device',
            'attributes': {'meaning': 'text', 'led_state': 'text', 'led_color': 'text'},
        },
        'Hazard': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Role': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Software': {'parent': None, 'key': None, 'within': None, 'attributes': {'version': 'text'}},
        'Procedure': {'parent': None, 'key': None, 'within': None, 'attributes': {'test_sequence': 'text'}},
    },
    relations={
        'HAS_COMPONENT': {'pairs': [['Device', 'Component']], 'attributes': {}},
        'CONSISTS_OF_DEVICE': {'pairs': [['Device', 'Device']], 'attributes': {}},
        'HAS_ACCESSORY': {'pairs': [['Device', 'Accessory']], 'attributes': {}},
        'COMPLIES_WITH': {'pairs': [['Device', 'Standard'], ['Specification', 'Standard']], 'attributes': {}},
        'HAS_SPECIFICATION': {
            'pairs': [
                ['Device', 'Specification'],
                ['Accessory', 'Specification'],
                ['Interface', 'Specification'],
                ['Component', 'Specification'],
            ],
            'attributes': {},
        },
        'HAS_INDICATOR': {'pairs': [['Device', 'Indicator']], 'attributes': {}},
        'SIGNALS_FAULT': {'pairs': [['Indicator', 'Fault']], 'attributes': {}},
        'RESOLVES_FAULT': {'pairs': [['Procedure', 'Fault']], 'attributes': {}},
        'HAS_INTERFACE': {'pairs': [['Device', 'Interface']], 'attributes': {}},
        'HAS_SOFTWARE': {'pairs': [['Device', 'Software']], 'attributes': {}},
        'CAUSES_HAZARD': {'pairs': [['Procedure', 'Hazard'], ['Device', 'Hazard']], 'attributes': {}},
        'IS_AUTHORIZED_TO_PERFORM': {'pairs': [['Role', 'Procedure']], 'attributes': {}},
        'HAS_FAULT': {'pairs': [['Device', 'Fault'], ['Accessory', 'Fault']], 'attributes': {}},
        'PERFORMED_ON': {'pairs': [['Procedure', 'Device'], ['Procedure', 'Accessory']], 'attributes': {}},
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
