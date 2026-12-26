"""Code of the project. The generator writes this file once and never changes it."""

from __future__ import annotations

from runic.rag.domain import ParsedDocument, Subject


def subject_of(document: ParsedDocument) -> Subject:
    """Say what a document is about.

    A passage often only says "the device". The model gets this name in place of it,
    and every passage shows it. Return ``many=True`` for a document about many things.
    """
    return Subject(name=document.title)
