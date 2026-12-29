"""Propose a draft ontology from evidence and questions, as in section 6."""

from runewright.proposing.domain import (
    KnownSubject,
    Progress,
    Proposal,
    ProposalError,
    TableMapping,
)
from runewright.proposing.repositories import load_known, save_proposal
from runewright.proposing.services import propose
from runewright.proposing.tables import runic_tables
