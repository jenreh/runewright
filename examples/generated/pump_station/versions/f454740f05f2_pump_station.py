# Generated from pump-station.ontology.yaml, version 0.3.0. Do not edit. Run the generator again after a change of the ontology.
"""Indexes for pump-station 0.3.0. The vector index depends on the embedding model, so the pipeline creates it."""
from typing import Any

message = 'indexes for pump-station 0.3.0'
revision = 'f454740f05f2'
down_revision = None
branch_labels: list[str] = []
depends_on: list[str] = []
irreversible = False
snapshot = False


def upgrade(op: Any) -> None:
    op.create_range_index('Entity', 'canonical_key')
    op.create_range_index('Chunk', 'id')
    op.create_range_index('ContentDocument', 'id')
    op.create_range_index('ContentSection', 'id')
    op.create_range_index('ContentPage', 'id')
    op.create_range_index('Entity', 'type')
    op.create_range_index('Entity', 'method')
    op.create_range_index('Entity', 'review')
    op.create_range_index('Chunk', 'source')
    op.create_range_index('Chunk', 'kind')
    op.create_range_index('Chunk', 'page')
    op.create_range_index('ContentDocument', 'source')
    op.create_range_index('ContentSection', 'source')
    op.create_range_index('ContentPage', 'source')
    op.create_range_index('Equipment', 'tag')
    op.create_range_index('Material', 'number')
    op.create_range_index('Room', 'number')
    op.create_range_index('Document', 'number')
    op.create_range_index('Standard', 'number')
    op.create_constraint("UNIQUE", "NODE", 'Entity', ['canonical_key'])
    op.create_constraint("UNIQUE", "NODE", 'Chunk', ['id'])
    op.create_constraint("UNIQUE", "NODE", 'ContentDocument', ['id'])
    op.create_constraint("UNIQUE", "NODE", 'ContentSection', ['id'])
    op.create_constraint("UNIQUE", "NODE", 'ContentPage', ['id'])
    op.create_fulltext_index('Entity', 'name', 'description', 'alias_text')
    op.create_fulltext_index('Chunk', 'text')


def downgrade(op: Any) -> None:
    op.drop_fulltext_index('Entity', 'name', 'description', 'alias_text')
    op.drop_fulltext_index('Chunk', 'text')
    op.drop_constraint("UNIQUE", "NODE", 'Entity', ['canonical_key'])
    op.drop_constraint("UNIQUE", "NODE", 'Chunk', ['id'])
    op.drop_constraint("UNIQUE", "NODE", 'ContentDocument', ['id'])
    op.drop_constraint("UNIQUE", "NODE", 'ContentSection', ['id'])
    op.drop_constraint("UNIQUE", "NODE", 'ContentPage', ['id'])
    op.drop_range_index('Entity', 'canonical_key')
    op.drop_range_index('Chunk', 'id')
    op.drop_range_index('ContentDocument', 'id')
    op.drop_range_index('ContentSection', 'id')
    op.drop_range_index('ContentPage', 'id')
    op.drop_range_index('Entity', 'type')
    op.drop_range_index('Entity', 'method')
    op.drop_range_index('Entity', 'review')
    op.drop_range_index('Chunk', 'source')
    op.drop_range_index('Chunk', 'kind')
    op.drop_range_index('Chunk', 'page')
    op.drop_range_index('ContentDocument', 'source')
    op.drop_range_index('ContentSection', 'source')
    op.drop_range_index('ContentPage', 'source')
    op.drop_range_index('Equipment', 'tag')
    op.drop_range_index('Material', 'number')
    op.drop_range_index('Room', 'number')
    op.drop_range_index('Document', 'number')
    op.drop_range_index('Standard', 'number')
