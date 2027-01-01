"""What the page and the dock say about the runs. All rules here need no database."""

from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Final

from runewright.base import DomainModel
from runewright.ontology import EntityType, Ontology
from runewright.testing import Measure, measure
from runewright_projects import time_ago
from runewright_ui.texts import text

from runewright_runs.backend.models import (
    Run,
    RunKind,
    RunStatus,
    Snapshot,
    StopReason,
    Wish,
)
from runewright_runs.backend.words import counted, dollars

_NEWS: Final = timedelta(days=1)
"""For so long the dock shows a run that has finished."""

_ENOUGH: Final = 3
"""After so many passages it is known how long the others take."""

_FACTOR: Final = {"split_things"}
"""These measures are factors and not shares."""

_NOTHING: Final = "–"


class StepCard(DomainModel):
    """One of the six steps of a project."""

    key: str
    title: str
    level: str
    """``done``, ``next``, ``later``, or the state of the run that does this step."""

    state: str
    result: str
    detail: str
    percent: int = 0
    is_current: bool = False
    """Whether something happens here, or would without a person."""


class DockStep(DomainModel):
    """A step in the dock."""

    title: str
    percent: int
    is_current: bool


class Dock(DomainModel):
    """What the dock says on every page of a project."""

    state: str = "idle"
    """``idle``, ``running``, ``paused``, ``stopped`` or ``finished``."""

    run_id: int = 0
    title: str
    line: str
    steps: list[DockStep] = []
    count: str = ""
    cost: str = ""
    actions: list[str] = []
    is_working: bool = False


class LimitRow(DomainModel):
    """A limit from section 8 of the concept."""

    name: str
    value: str
    limit: str
    state: str = ""
    """``met``, ``missed``, or nothing if nothing was counted."""


class Page(DomainModel):
    """The run that a person has open."""

    id: int
    title: str
    about: str
    notice: str = ""
    hint: str = ""
    head: str
    source: str = ""
    language: str = ""
    words: list[dict[str, str]] = []
    relation: str = ""
    relation_state: str = ""
    is_refused: bool = False
    things: str
    relations: str
    spent: str
    notes: list[str] = []
    actions: list[str] = []


class HistoryRow(DomainModel):
    """A run in the list of all runs."""

    id: int
    title: str
    started: str
    passages: str
    found: str
    cost: str
    level: str
    state: str
    is_deletable: bool = False


# ── Words ────────────────────────────────────────────────────────────────


def _minutes(seconds: float, key: str = "run.minutes") -> str:
    minutes = round(seconds / 60)
    return counted(key, minutes) if minutes else text(f"{key}.zero")


def _passages(run: Run) -> str:
    return text("run.passages", done=run.done, total=run.total) if run.total else ""


def _percent(part: int, all_: int) -> int:
    return round(100 * part / all_) if all_ else 0


def _title(run: Run, state: str = "") -> str:
    state = state or {RunStatus.WAITING: "running"}.get(run.status, run.status)
    return text(f"run.{run.kind}.{state}", version=run.version)


def _found(run: Run) -> str:
    return text(
        "run.found",
        things=counted("run.things_count", run.things),
        relations=counted("run.relations_count", run.relations),
    )


def _drafted(run: Run) -> str:
    return text(
        "run.found",
        things=counted("run.types_count", run.types_drafted),
        relations=counted("run.relations_count", run.relations_drafted),
    )


def _met(run: Run, key: str = "run.met_of") -> str:
    known = [each.met for each in run.measures if each.met is not None]
    return text(key, version=run.version, met=sum(known), count=len(known))


def _source(run: Run) -> str:
    seen = run.glimpse
    if seen is None:
        return ""
    if seen.page is None:
        return seen.document
    return text("run.page", document=seen.document, page=seen.page)


# ── Steps ────────────────────────────────────────────────────────────────


def _step(key: str, level: str, result: str, detail: str, percent: int = 0) -> StepCard:
    return StepCard(
        key=key,
        title=text(f"run.step.{key}"),
        level=level,
        state=text(f"run.state.{level}"),
        result=result,
        detail=detail,
        percent=100 if level == "done" else percent,
        is_current=level not in {"done", "next", "later"},
    )


def _open(key: str) -> StepCard:
    texts = (text(f"run.step.{key}_open"), text(f"run.step.{key}_open_hint"))
    return _step(key, "later", *texts)


def _reading_step(seen: Snapshot) -> StepCard:
    """The documents are read as soon as they are uploaded, without a run."""
    if not seen.sources:
        return _open("read")
    count = len(seen.sources)
    done = sum(not each.is_open for each in seen.sources)
    if done < count:
        return _step(
            "read",
            "running",
            text("run.step.read_part", done=done, count=count),
            text("run.step.read_part_hint"),
            _percent(done, count),
        )
    tables = sum(each.tables for each in seen.sources)
    figures = sum(each.figures for each in seen.sources)
    records = sum(each.passages for each in seen.sources) + tables + figures
    return _step(
        "read",
        "done",
        text(
            "run.step.read_result",
            records=counted("run.tidy.records", records),
            pages=counted("run.tidy.pages", sum(each.pages for each in seen.sources)),
        ),
        text(
            "run.step.read_kinds",
            tables=counted("run.tidy.tables", tables),
            figures=counted("run.tidy.figures", figures),
        ),
    )


def _working_step(key: str, run: Run) -> StepCard:
    things = counted("run.things_count", run.things)
    return _step(
        key,
        run.status,
        _passages(run) or text("dock.starts"),
        text("run.step.so_far", things=things),
        _percent(run.done, run.total),
    )


def _proposal_steps(drafting: Run | None, drafted: Run | None) -> list[StepCard]:
    if drafting and not drafting.is_drafting:
        return [_working_step("propose", drafting), _open("consolidate")]
    source = drafting or drafted
    if source is None:
        return [_open("propose"), _open("consolidate")]
    passages = counted("run.passages_count", source.done)
    proposed = _step(
        "propose",
        "done",
        _found(source),
        text("run.step.propose_from", passages=passages),
    )
    if drafting:
        half = _step("consolidate", drafting.status, text("run.step.drafting"), "", 50)
        return [proposed, half]
    version = text("run.step.version", version=source.version)
    return [proposed, _step("consolidate", "done", _drafted(source), version)]


def steps(seen: Snapshot) -> list[StepCard]:
    """Return where the project is. The first open step is the next one."""
    active = seen.last if seen.last and seen.last.is_active else None
    drafting = active if active and active.kind == RunKind.TYPES else None
    testing = active if active and active.kind == RunKind.READ else None
    drafted, measured = seen.drafted, seen.measured
    is_tested = drafted and measured and drafted.version == measured.version
    if testing:
        test = _working_step("test", testing)
    elif measured and is_tested and not drafting:
        test = _step("test", "done", _met(measured), _found(measured))
    else:
        test = _open("test")
    cards = [
        _reading_step(seen),
        *_proposal_steps(drafting, drafted),
        test,
        _open("workshop"),
        _open("release"),
    ]
    for number, card in enumerate(cards):
        if card.level == "later":
            state = text("run.state.next")
            cards[number] = card.model_copy(update={"level": "next", "state": state})
            break
    return cards


# ── Page ─────────────────────────────────────────────────────────────────


def _to_go(run: Run) -> str:
    """Say how long the other passages take, if this can be known."""
    left = run.total - run.done
    if run.done < _ENOUGH or not left:
        return ""
    is_draft = run.kind == RunKind.TYPES
    key = f"run.to_go{'_passages' if is_draft else ''}{'' if run.spent else '_free'}"
    return text(
        key,
        left=_minutes(run.seconds / run.done * left, "run.left"),
        dollars=dollars(run.spent / run.done * left),
    )


def _about(run: Run, now: datetime) -> str:
    when = time_ago(run.created, now)
    if run.started_by:
        about = text("run.about", name=run.started_by, when=when, model=run.model)
    else:
        about = text("run.about_unknown", when=when, model=run.model)
    sentences = [about]
    if run.is_active:
        sentences.append(_to_go(run))
        sentences.append(text("run.limit", limit=dollars(run.cost_limit)))
    else:
        minutes, cost = _minutes(run.seconds), dollars(run.spent)
        sentences.append(text("run.needed", minutes=minutes, dollars=cost))
    return " ".join(filter(None, sentences))


def _notice(run: Run) -> tuple[str, str]:
    """Return what a person should know, and what it means."""
    if run.reason:
        return (
            text(f"run.reason.{run.reason}", limit=dollars(run.cost_limit)),
            text(f"run.reason_hint.{run.reason}", problem=run.problem),
        )
    if run.is_left_alone:
        return text("run.no_worker"), text("run.no_worker_hint")
    if run.wish:
        key = "pausing" if run.wish == Wish.PAUSE else "ending"
        return text(f"run.{key}"), text("run.halting_hint")
    return "", ""


def _way_on(run: Run) -> str:
    """Return the button that lets a stopped run go on."""
    return "raise" if run.reason == StopReason.LIMIT else "retry"


def _actions(seen: Snapshot, run: Run) -> list[str]:
    """Return what the person can do with the run that is open."""
    is_free = not (seen.last and seen.last.is_active)
    if run.is_active:
        actions = {
            RunStatus.PAUSED: ["resume", "end", "limit"],
            RunStatus.STOPPED: ["end", _way_on(run)],
        }.get(run.status, ["pause", "end", "limit"])
        if run.wish:
            actions = ["end", "limit"]
        if run.is_left_alone:
            actions = ["end"]
    else:
        actions = ["new"] if is_free else []
    if not seen.can_edit:
        actions = []
    is_draft = run.kind == RunKind.TYPES and run.status == RunStatus.FINISHED
    return [*actions, *(["download"] if is_draft else [])]


def page(seen: Snapshot, now: datetime) -> Page | None:
    """Return what the page says about the run that is open."""
    run = seen.run
    if run is None:
        return None
    notice, hint = _notice(run)
    head = "running" if run.is_working else "halted" if run.is_active else "last"
    glimpse = run.glimpse
    is_refused = bool(glimpse and glimpse.refused)
    relation = glimpse.relation if glimpse else ""
    is_checked = run.kind == RunKind.READ
    kind = "refused" if is_refused else "allowed" if is_checked else "new"
    return Page(
        id=run.id,
        title=_title(run),
        about=_about(run, now),
        notice=notice,
        hint=hint,
        head=text(f"run.head.{head}"),
        source=_source(run),
        language=glimpse.language if glimpse else "",
        words=[word.model_dump() for word in glimpse.words] if glimpse else [],
        relation=relation,
        relation_state=text(f"run.relation.{kind}") if relation else "",
        is_refused=is_refused,
        things=f"{run.things:,}",
        relations=f"{run.relations:,}",
        spent=dollars(run.spent),
        notes=run.notes,
        actions=_actions(seen, run),
    )


# ── Limits ───────────────────────────────────────────────────────────────


def _value(each: Measure, number: float) -> str:
    if each.code in _FACTOR:
        return f"{number:.2f}"
    return f"{100 * number:.1f}".removesuffix(".0") + "%"


def _limit_row(each: Measure) -> LimitRow:
    limit = _value(each, each.limit or 0)
    state = {None: "", True: "met", False: "missed"}[each.met]
    return LimitRow(
        name=text(f"run.measure.{each.code}"),
        value=_NOTHING if each.value is None else _value(each, each.value),
        limit=text(f"run.at_{'least' if each.at_least else 'most'}", value=limit),
        state=state,
    )


_ANY: Final = EntityType(
    id="thing", name="Thing", label={}, definition="Any thing.", status="proposed"
)
_NOT_MEASURED: Final = measure(
    Ontology(format="runewright/1", id="none", version="0", types=[_ANY]), []
)
"""All limits, before anything was counted."""


def _measured(seen: Snapshot) -> Run | None:
    """Return the open run if it has results, or the last test."""
    return seen.run if seen.run and seen.run.measures else seen.measured


def limits(seen: Snapshot) -> list[LimitRow]:
    """Return the limits with the last results."""
    measured = _measured(seen)
    rows = measured.measures if measured else _NOT_MEASURED
    return [_limit_row(each) for each in rows]


def measured_version(seen: Snapshot) -> str:
    """Return the version whose results ``limits`` shows."""
    measured = _measured(seen)
    return measured.version if measured else ""


# ── Dock ─────────────────────────────────────────────────────────────────


def _idle(seen: Snapshot) -> Dock:
    if seen.measured:
        line = _met(seen.measured, "dock.keeps")
    elif seen.drafted:
        line = _title(seen.drafted)
    else:
        line = text("dock.no_version")
    actions = ["new"] if seen.can_edit else []
    return Dock(title=text("dock.idle"), line=line, actions=actions)


def _halted(run: Run) -> tuple[str, str]:
    """Return who paused a run or why it stopped, and what is safe."""
    if run.status == RunStatus.PAUSED:
        line = text("dock.continues", number=run.done + 1)
        if not run.halted_by:
            return _title(run), line
        return text(f"run.{run.kind}.paused_by", name=run.halted_by), line
    line = text("dock.saved", number=run.done) if run.done else text("dock.not_saved")
    return _notice(run)[0], line


def _working(run: Run) -> tuple[str, str]:
    """Return what a run does now."""
    title, _ = _notice(run)
    if run.is_drafting:
        line = text("dock.drafting")
    elif source := _source(run):
        line = text("dock.reading", source=source)
    else:
        line = text("dock.starts")
    return title or _title(run), line


def _dock_actions(seen: Snapshot, run: Run) -> list[str]:
    if run.status == RunStatus.FINISHED:
        return ["download", "open"] if run.kind == RunKind.TYPES else ["open"]
    if not seen.can_edit or not run.is_active:
        return ["open"]
    if run.status == RunStatus.STOPPED:
        return ["keep", _way_on(run)]
    if run.wish or run.is_left_alone:
        return ["keep", "open"]
    return ["resume"] if run.status == RunStatus.PAUSED else ["open"]


def dock(seen: Snapshot, now: datetime) -> Dock:
    """Return what the dock says."""
    run = seen.last
    if run is None or run.status == RunStatus.ENDED:
        return _idle(seen)
    if run.ended_at and now - run.ended_at >= _NEWS:
        return _idle(seen)
    if run.status == RunStatus.FINISHED:
        title = _title(run)
        is_draft = run.kind == RunKind.TYPES
        line = _drafted(run) if is_draft else _met(run)
    elif run.is_working:
        title, line = _working(run)
    else:
        title, line = _halted(run)
    return Dock(
        state="running" if run.is_working else run.status,
        run_id=run.id,
        title=title,
        line=line,
        steps=[
            DockStep(title=card.title, percent=card.percent, is_current=card.is_current)
            for card in steps(seen)
        ],
        count=_passages(run),
        cost=dollars(run.spent),
        actions=_dock_actions(seen, run),
        is_working=run.is_working,
    )


# ── All runs ─────────────────────────────────────────────────────────────


def history(runs: Sequence[Run], now: datetime) -> list[HistoryRow]:
    """Return the list of all runs."""

    def row(run: Run) -> HistoryRow:
        key = "short" if run.version else "short_open"
        return HistoryRow(
            id=run.id,
            title=text(f"run.{run.kind}.{key}", version=run.version),
            started=", ".join(
                filter(None, [run.started_by, time_ago(run.created, now)])
            ),
            passages=text("run.done_of", done=run.done, total=run.total),
            found=_found(run),
            cost=dollars(run.spent),
            level=run.status,
            state=text(f"run.state.{run.status}"),
            is_deletable=not run.is_active,
        )

    return [row(run) for run in runs]
