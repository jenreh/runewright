# Generated from stulz-climate.ontology.yaml, version 0.3.0. Do not edit. Run the generator again after a change of the ontology.
"""Connects the ontology with the ingestion and the hybrid search of runic."""
from __future__ import annotations

from typing import Any

import contentgraph as content

from . import custom, models

SPEC = content.Spec(
    name='stulz-climate',
    version='0.3.0',
    hash='f366fdec83ca62c43fff6fe45c6614abd3a950266712053adf838025d8ef5c9d',
    main='Device',
    types={
        'Device': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'DeviceSeries': {'parent': None, 'key': None, 'within': 'Device', 'attributes': {}},
        'ErrorCode': {
            'parent': None,
            'key': 'error_code',
            'within': None,
            'attributes': {'error_code': 'text', 'alarm_description': 'text', 'cause': 'text', 'remedy': 'text'},
        },
        'Accessory': {
            'parent': None,
            'key': None,
            'within': 'Device',
            'attributes': {'item_number': 'text', 'explanation': 'text', 'size': 'text'},
        },
        'Component': {
            'parent': None,
            'key': None,
            'within': 'Device',
            'attributes': {
                'function': 'text',
                'explanation': 'text',
                'maintenance_interval_half_yearly': 'yes_no',
                'maintenance_interval_yearly': 'yes_no',
                'maintenance_interval_every_5_years': 'yes_no',
                'dimension': 'text',
            },
        },
        'Activity': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Hazard': {
            'parent': None,
            'key': None,
            'within': None,
            'attributes': {'meaning': 'text', 'signal_word': 'text', 'consequence_if_ignored': 'text'},
        },
        'Role': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Standard': {'parent': None, 'key': None, 'within': None, 'attributes': {}},
        'Substance': {
            'parent': None,
            'key': None,
            'within': None,
            'attributes': {'glycol_share': 'number', 'freezing_limit_temperature': 'number'},
        },
        'System': {'parent': None, 'key': None, 'within': 'Device', 'attributes': {}},
        'NamedValue': {
            'parent': None,
            'key': None,
            'within': 'Device',
            'attributes': {'value': 'text', 'condition': 'text'},
        },
    },
    relations={
        'BELONGS_TO_SERIES': {'pairs': [['Device', 'DeviceSeries']], 'attributes': {}},
        'COMPATIBLE_WITH': {
            'pairs': [['Device', 'Device'], ['Device', 'DeviceSeries'], ['DeviceSeries', 'DeviceSeries']],
            'attributes': {},
        },
        'PART_OF_SYSTEM': {'pairs': [['Device', 'System'], ['Component', 'System']], 'attributes': {}},
        'HAS_VALUE': {
            'pairs': [
                ['Device', 'NamedValue'],
                ['DeviceSeries', 'NamedValue'],
                ['Component', 'NamedValue'],
                ['Accessory', 'NamedValue'],
                ['Activity', 'NamedValue'],
                ['Substance', 'NamedValue'],
            ],
            'attributes': {},
        },
        'DISPLAYS_ERROR': {'pairs': [['Device', 'ErrorCode']], 'attributes': {}},
        'CAUSED_BY': {'pairs': [['ErrorCode', 'Component']], 'attributes': {}},
        'REMEDIES': {'pairs': [['Activity', 'ErrorCode']], 'attributes': {}},
        'EXTENDS_OR_CONTROLS': {
            'pairs': [
                ['Accessory', 'Device'],
                ['Accessory', 'DeviceSeries'],
                ['Accessory', 'Component'],
                ['Accessory', 'Accessory'],
            ],
            'attributes': {},
        },
        'HAS_PART': {
            'pairs': [['Device', 'Component'], ['DeviceSeries', 'Component'], ['Component', 'Component']],
            'attributes': {},
        },
        'MAINTAINS': {'pairs': [['Activity', 'Component']], 'attributes': {}},
        'HAS_HAZARD': {
            'pairs': [['Activity', 'Hazard'], ['Substance', 'Hazard'], ['Component', 'Hazard']],
            'attributes': {},
        },
        'MAY_PERFORM': {'pairs': [['Role', 'Activity']], 'attributes': {}},
        'IS_SUBJECT_TO': {'pairs': [['Device', 'Standard'], ['Activity', 'Standard']], 'attributes': {}},
        'USES_ACCESSORY': {'pairs': [['Activity', 'Accessory']], 'attributes': {}},
        'USES_SUBSTANCE': {'pairs': [['Activity', 'Substance'], ['Component', 'Substance']], 'attributes': {}},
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
