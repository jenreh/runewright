"""What the dialog "New analysis" offers. All rules here need no database."""

from collections.abc import Sequence

from runewright.base import DomainModel
from runewright_ui.texts import text

from runewright_runs.backend.estimate import Estimate, estimate
from runewright_runs.backend.models import NewRun, Options, Refusal, RunKind, Source
from runewright_runs.backend.words import counted, dollars, model_label


class DocumentChoice(DomainModel):
    """A document in the dialog."""

    id: int
    name: str
    state: str = ""
    """Why a run cannot read the document, or nothing."""

    size: str = ""
    is_chosen: bool = False


class Offer(DomainModel):
    """The dialog for the choices that a person has made so far."""

    documents: list[DocumentChoice] = []
    has_all: bool = False
    version: str = ""
    model: str = ""
    summary: str = ""
    cost: str = ""
    refusal: str = ""
    """Why the run cannot start, or nothing."""


def refusal_text(reason: Refusal) -> str:
    """Say why something does not work and what helps."""
    return text(f"run.refusal.{reason}")


def readable(options: Options, kind: RunKind) -> list[int]:
    """Return the documents that this kind of run can read."""
    return [
        each.id for each in options.sources if not each.is_open and each.count(kind)
    ]


def _state(source: Source, kind: RunKind) -> str:
    if source.is_open:
        return text("start.document_open")
    if source.count(kind):
        return ""
    return text("start.document_tables" if source.tables else "start.document_empty")


def _refusal(options: Options, kind: RunKind, chosen: Sequence[int]) -> str:
    reasons = {
        Refusal.ALREADY_RUNS: options.is_busy,
        Refusal.NO_MODEL: not options.model,
        Refusal.NO_VERSION: kind == RunKind.READ and not options.version,
        Refusal.NO_DOCUMENTS: not chosen,
    }
    return next((refusal_text(each) for each, holds in reasons.items() if holds), "")


def _cost(options: Options, costs: Estimate) -> str:
    if not costs.cost:
        return text("start.cost_free") if costs.passages else ""
    # A cent is the least that a person has to think about.
    amount = dollars(max(costs.cost, 0.01))
    return text("start.cost", dollars=amount, limit=dollars(options.cost_limit))


def offer(options: Options, kind: RunKind, chosen: Sequence[int], passes: int) -> Offer:
    """Return the dialog. Documents that cannot be read are never chosen."""
    possible = readable(options, kind)
    chosen = [id_ for id_ in possible if id_ in chosen]
    new = NewRun(kind=kind, documents=chosen, passes=passes) if chosen else None
    costs = estimate(options, new) if new else Estimate()
    is_known = kind == RunKind.TYPES or options.version
    return Offer(
        documents=[
            DocumentChoice(
                id=each.id,
                name=each.name,
                state=_state(each, kind),
                size=(
                    counted("run.passages_count", each.count(kind))
                    if each.id in possible
                    else ""
                ),
                is_chosen=each.id in chosen,
            )
            for each in options.sources
        ],
        has_all=chosen == possible,
        version=(
            text("run.step.version", version=options.version)
            if options.version
            else text("start.no_version")
        ),
        model=(
            text("start.model_value", model=model_label(options.model))
            if options.model
            else text("start.no_model")
        ),
        summary=text(
            "start.sum",
            passages=counted("run.passages_count", costs.passages),
            documents=counted("start.documents_count", costs.documents),
        ),
        cost=_cost(options, costs) if is_known and options.model else "",
        refusal=_refusal(options, kind, chosen),
    )
