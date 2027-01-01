import asyncio

import pytest
from pydantic import BaseModel
from runewright.evidence import Evidence
from runewright.ontology import Question, find_problems
from runewright.proposing import Progress, ProposalError, propose
from runewright.proposing.calls import Limited
from runewright.proposing.domain import (
    Details,
    KnownSubject,
    Pair,
    Plan,
    RelationsAnswer,
    TableAnswer,
)
from runewright.proposing.drafting import (
    Drafting,
    Weakness,
    frequent_pairs,
    seen_often,
    usual_work,
)

from tests.support.proposing import QUESTIONS, RECORDS, _answer, _planned


class Fake:
    name = "fake"

    def __init__(self) -> None:
        self.asked: list[tuple[str, str]] = []

    async def ask[T: BaseModel](
        self, instructions: str, text: str, output_type: type[T], run: int
    ) -> T | None:
        self.asked.append((output_type.__name__, text))
        answer = _answer(output_type.__name__, instructions, text)
        return output_type.model_validate(answer)


def test_two_documents_give_a_checked_draft() -> None:
    model = Fake()

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))

    ontology = result.ontology
    assert [t.name for t in ontology.types] == ["Pump", "Room"]
    assert [a.name for a in ontology.types[0].attributes] == ["tag", "pressure"]
    assert ontology.main == "Pump"
    assert [f for f in find_problems(ontology) if f.severity == "error"] == []
    assert result.subjects["manual"].aliases == ["the pump"]
    assert result.tables["t1"].kind == "pump"
    assert result.support["Pump"] == ["p1", "t1"]
    assert result.support["LOCATED_IN"] == ["p1"]


def test_the_model_sees_the_subject_and_the_note() -> None:
    model = Fake()

    asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))

    asked = dict(reversed(model.asked))
    assert "Pump P-1 manual" in asked["SubjectAnswer"]
    assert "P-1" in asked["PassageAnswer"]


def test_figures_change_nothing_that_the_model_sees() -> None:
    figures = [
        RECORDS[0].model_copy(update={"id": f"f{n}", "kind": "figure", "text": text})
        for n, text in enumerate(("", "", "Figure 1: A pump from the side"))
    ]
    with_figures, without = Fake(), Fake()

    for model, records in ((with_figures, [*figures, *RECORDS]), (without, RECORDS)):
        asyncio.run(propose("demo", ["en"], QUESTIONS, records, model))

    assert with_figures.asked == without.asked


def test_a_table_is_mapped_three_times_and_only_until_confirmed() -> None:
    model = Fake()
    first = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))
    assert [s for s, _ in model.asked].count("TableAnswer") == 3

    again = Fake()
    confirmed = {"t1": first.tables["t1"].model_copy(update={"confirmed": True})}
    asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, again, tables=confirmed))

    assert "TableAnswer" not in [s for s, _ in again.asked]


@pytest.mark.parametrize("kind", ["parts_list", "room_label"])
def test_the_tables_of_drawings_are_mapped_like_other_tables(kind: str) -> None:
    records = [*RECORDS[:2], RECORDS[2].model_copy(update={"kind": kind})]

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, records, Fake()))

    assert result.tables["t1"].kind == "pump"


def test_questions_are_needed() -> None:
    with pytest.raises(ProposalError, match="question"):
        asyncio.run(propose("demo", ["en"], [], RECORDS, Fake()))


def test_a_model_without_a_valid_draft_is_reported() -> None:
    class Silent(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            return None

    with pytest.raises(ProposalError, match="draft"):
        asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, Silent()))


def test_somebody_can_follow_the_work() -> None:
    steps: list[Progress] = []

    async def follow(step: Progress) -> None:
        steps.append(step)

    asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, Fake(), on_progress=follow))

    first, read, last = steps
    assert (first.stage, first.done, first.total) == ("passages", 0, 1)
    assert (read.stage, read.done, read.total) == ("passages", 1, 1)
    assert read.record == "p1"
    assert "P-1" in [t.name for t in read.things]
    assert last.stage == "draft"


# ── Rules of the loop ──────────────────────────────────────────────────────


def test_reading_stops_when_two_batches_add_no_kind() -> None:
    many = [
        Evidence(
            id=f"{d}{i:03}",
            document_id=d,
            kind="prose",
            text="Pump P-1 stands in room R-2.",
        )
        for d in "ab"
        for i in range(125)
    ]
    model = Fake()

    asyncio.run(propose("demo", ["en"], QUESTIONS, many, model))

    assert [s for s, _ in model.asked].count("PassageAnswer") == 150


def test_a_draft_can_be_limited_to_some_passages_of_all_documents() -> None:
    many = [
        Evidence(
            id=f"{d}{i:03}",
            document_id=d,
            kind="prose",
            text=f"Pump P-1 stands in room {d}-{i}.",
        )
        for d in "ab"
        for i in range(40)
    ]
    model = Fake()

    asyncio.run(propose("demo", ["en"], QUESTIONS, many, model, passages=6))

    read = [t.splitlines()[-1] for s, t in model.asked if s == "PassageAnswer"]
    assert sorted(read) == [
        f"Pump P-1 stands in room {d}-{i}." for d in "ab" for i in range(3)
    ]


def test_the_error_of_a_draft_is_sent_back_to_the_model() -> None:
    class Forgetful(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            answer = await super().ask(instructions, text, output_type, run)
            if isinstance(answer, RelationsAnswer) and run == 0:
                return answer.model_copy(update={"paths": []})
            return answer

    model = Forgetful()

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))

    second = [t for s, t in model.asked if s == "RelationsAnswer"][1]
    assert "q1: no path through the graph" in second
    assert result.ontology.questions[0].paths


def test_a_type_without_a_pair_with_the_main_type_is_sent_back() -> None:
    """Most passages name a thing next to the subject of the document only."""

    class Detour(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            answer = await super().ask(instructions, text, output_type, run)
            if isinstance(answer, RelationsAnswer) and run == 0:
                pairs = [{"source": "Room", "target": "Room"}]
                first = answer.relations[0].model_copy(
                    update={"pairs": [Pair(**pairs[0])]}
                )
                path = answer.paths[0].model_copy(
                    update={"path": ["Room", "LOCATED_IN", "Room"]}
                )
                return answer.model_copy(
                    update={"relations": [first], "paths": [path], "main": "Pump"}
                )
            return answer

    model = Detour()

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))

    second = [t for s, t in model.asked if s == "RelationsAnswer"][1]
    assert "Room: no relation connects it directly with Pump" in second
    assert result.ontology.relations[0].pairs == [("Pump", "Room")]


def test_a_frequent_pair_of_the_documents_without_a_relation_is_sent_back() -> None:
    class Detour(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            answer = await super().ask(instructions, text, output_type, run)
            if isinstance(answer, RelationsAnswer) and run == 0:
                relation = answer.relations[0].model_copy(
                    update={"pairs": [Pair(source="Pump", target="Pump")]}
                )
                return answer.model_copy(update={"relations": [relation], "main": ""})
            return answer

    model = Detour()

    asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))

    second = [t for s, t in model.asked if s == "RelationsAnswer"][1]
    assert "Pump and Room: often related in the documents (STANDS_IN" in second


def test_a_relation_that_joins_two_verbs_is_sent_back() -> None:
    """INCLUDES_OR_EXCLUDES says nothing: a fact could mean either of them."""

    class Joined(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            answer = await super().ask(instructions, text, output_type, run)
            if isinstance(answer, RelationsAnswer) and run == 0:
                name = "LOCATED_IN_OR_OUTSIDE_OF"
                relation = answer.relations[0].model_copy(update={"name": name})
                path = answer.paths[0].model_copy(
                    update={"path": ["Pump", name, "Room"]}
                )
                return answer.model_copy(
                    update={"relations": [relation], "paths": [path]}
                )
            return answer

    model = Joined()

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))

    second = [t for s, t in model.asked if s == "RelationsAnswer"][1]
    assert "LOCATED_IN_OR_OUTSIDE_OF: the name joins two verbs" in second
    assert [r.name for r in result.ontology.relations] == ["LOCATED_IN"]


@pytest.mark.parametrize(
    ("answers", "many"),
    [
        (["several_different", "one", "several_different"], True),
        (["several_alike", "several_alike", "several_different"], False),
    ],
)
def test_a_document_has_many_subjects_if_it_tells_them_apart(
    answers: list[str], many: bool
) -> None:
    """A manual for two models has one subject. A price list has many."""

    class Votes(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            if output_type.__name__ == "Scope":
                assert "Type: Pump: A Pump." in text
                return output_type.model_validate({"answer": answers[run]})
            return await super().ask(instructions, text, output_type, run)

    kept = {"list": KnownSubject(name="All pumps", many=not many, confirmed=True)}

    result = asyncio.run(
        propose("demo", ["en"], QUESTIONS, RECORDS, Votes(), subjects=kept)
    )

    assert result.subjects["manual"].many is many
    assert result.subjects["list"].many is not many


def test_work_is_usual_on_a_type_that_takes_a_good_share_of_it() -> None:
    pairs = {
        ("Work", "Part"): ["REMOVE"] * 12,
        ("Work", "Pump"): ["TEST"] * 7,
        ("Work", "Room"): ["CLEAN"] * 9,
        ("Part", "Room"): ["STANDS_IN"] * 40,
    }

    assert usual_work(pairs, {"Work"}) == {("Work", "Part")}


@pytest.mark.parametrize(("share", "least"), [(1, 10), (0.5, 5), (0.01, 3)])
def test_fewer_mentions_are_enough_if_only_a_part_was_read(
    share: float, least: int
) -> None:
    assert seen_often(share) == least
    pairs = {
        ("Pump", "Part"): ["HAS"] * 1000,
        ("Work", "Part"): ["REMOVE"] * least,
        ("Work", "Room"): ["CLEAN"] * (least - 1),
    }

    assert usual_work(pairs, {"Work"}, share) == {("Work", "Part")}
    assert frozenset(("Work", "Part")) in frequent_pairs(pairs, share)
    assert frozenset(("Work", "Room")) not in frequent_pairs(pairs, share)


def test_a_pair_is_frequent_if_it_matters_for_one_of_its_types() -> None:
    """A rare type has few relations, so its share of all of them is always small."""
    pairs = {
        ("Pump", "Part"): ["HAS"] * 1000,
        ("Substance", "Hazard"): ["CAUSES"] * 10,
        ("Pump", "Hazard"): ["HAS"] * 25,
        ("Pump", "Substance"): ["HOLDS"] * 9,
    }

    assert set(frequent_pairs(pairs)) == {
        frozenset(("Pump", "Part")),
        frozenset(("Substance", "Hazard")),
        frozenset(("Pump", "Hazard")),
    }


def test_a_weak_draft_is_better_than_one_with_an_error() -> None:
    """A draft whose question has no path loses against one with softer gaps."""
    errors = Weakness(errors=1, gaps=0)
    gaps = Weakness(errors=0, gaps=5)

    assert min(errors, gaps) == gaps


def test_a_name_that_is_not_shared_marks_the_type() -> None:
    class Local(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            if output_type.__name__ == "Identity":
                return output_type.model_validate({"answer": "each_has_its_own"})
            answer = await super().ask(instructions, text, output_type, run)
            if isinstance(answer, RelationsAnswer):
                return answer.model_copy(update={"main": "Room"})
            return answer

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, Local()))

    assert result.ontology.types[0].within == "Room"


def test_a_repair_is_kept_if_it_raises_the_score() -> None:
    class Narrow(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            answer = await super().ask(instructions, text, output_type, run)
            if isinstance(answer, Plan) and "Draft:" not in text:
                return answer.model_copy(update={"types": answer.types[:1]})
            return answer

    model = Narrow()

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, model))

    repairs = [t for s, t in model.asked if s == "Plan" and "Draft:" in t]
    assert all("by the same names" not in t for t in repairs)  # no such pair here
    assert "room |" in repairs[0]
    assert [t.name for t in result.ontology.types] == ["Pump", "Room"]


# ── What the first run with a real model showed ────────────────────────────


@pytest.mark.parametrize("answer", [Plan, RelationsAnswer])
def test_no_answer_has_a_field_with_free_keys(answer: type[BaseModel]) -> None:
    """A hosted model in strict mode can only return such a field empty."""
    schema = answer.model_json_schema()

    for part in [schema, *schema["$defs"].values()]:
        for name, field in part["properties"].items():
            assert not isinstance(field.get("additionalProperties"), dict), name


def test_a_path_names_its_question_by_a_closed_choice() -> None:
    class Looking(Fake):
        choices: list[str]

        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            if output_type.__name__ == "RelationsAnswer":
                part = output_type.model_json_schema()["$defs"]["PathPlan"]
                self.choices = part["properties"]["question"].get("enum", [])
            return await super().ask(instructions, text, output_type, run)

    second = Question(id="q2", text="Where is a room?", priority="should")
    model = Looking()

    asyncio.run(propose("demo", ["en"], [*QUESTIONS, second], RECORDS, model))

    assert model.choices == ["q1", "q2"]


def test_the_identity_question_shows_the_passages_with_the_name() -> None:
    intro = Evidence(
        id="a0", document_id="manual", kind="prose", text="Read this first."
    )
    model = Fake()

    asyncio.run(propose("demo", ["en"], QUESTIONS, [intro, *RECORDS], model))

    asked = next(t for s, t in model.asked if s == "Identity" and "Name: P-1" in t)
    passages = [line for line in asked.splitlines() if line.startswith("Passage")]
    assert len(passages) == 2
    assert all("P-1" in line for line in passages)


def test_an_attribute_that_no_document_has_is_dropped() -> None:
    class Inventive(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            answer = await super().ask(instructions, text, output_type, run)
            if isinstance(answer, Details) and "type Pump" in text:
                made_up = answer.attributes[0].model_copy(
                    update={"name": "serial_number"}
                )
                return answer.model_copy(
                    update={"attributes": [*answer.attributes, made_up]}
                )
            return answer

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, Inventive()))

    assert [a.name for a in result.ontology.types[0].attributes] == ["tag", "pressure"]


def test_an_attribute_without_a_number_in_its_cells_is_text() -> None:
    """runic would drop each value, because it cannot be read as a number."""
    table = RECORDS[2]
    header, rows = table.data["header"], table.data["rows"]
    words = [[row[0], *["low" for _ in row[1:]]] for row in rows]
    records = [
        *RECORDS[:2],
        table.model_copy(update={"data": {"header": header, "rows": words}}),
    ]
    model = Fake()

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, records, model))

    pressure = result.ontology.types[0].attributes[1]
    assert (pressure.name, pressure.type, pressure.unit) == ("pressure", "text", None)
    # The question to the model stays the same
    assert any("pressure (number, bar)" in t for s, t in model.asked if s == "Details")


def test_an_attribute_with_a_renamed_column_keeps_its_source() -> None:
    """runic uses "type" itself, so the attribute gets another name."""

    class Typed(Fake):
        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            answer = await super().ask(instructions, text, output_type, run)
            if isinstance(answer, TableAnswer):
                tag, pressure = answer.columns
                renamed = pressure.model_copy(update={"name": "type"})
                return answer.model_copy(update={"columns": [tag, renamed]})
            if isinstance(answer, Details) and "type Pump" in text:
                first, second = answer.attributes
                renamed = second.model_copy(update={"name": "type"})
                return answer.model_copy(update={"attributes": [first, renamed]})
            return answer

    result = asyncio.run(propose("demo", ["en"], QUESTIONS, RECORDS, Typed()))

    assert result.support["Pump.pump_type"] == ["t1"]


def test_a_repair_names_the_types_that_share_their_names() -> None:
    class Twice(Fake):
        """Calls every pump a model too."""

        async def ask[T: BaseModel](
            self, instructions: str, text: str, output_type: type[T], run: int
        ) -> T | None:
            answer = await super().ask(instructions, text, output_type, run)
            if output_type.__name__ == "Plan" and "Draft:" not in text:
                types = [_planned("Pump"), _planned("Model")]
                return output_type.model_validate({"types": types})
            if output_type.__name__ == "Assignment" and "- Model:" in instructions:
                answers = [
                    {"kind": "pump", "type": "Pump"},
                    {"kind": "model", "type": "Model"},
                ]
                return output_type.model_validate({"answers": answers})
            return answer

    names = ["P-1", "P-2", "P-3"]
    things = [(k, n, "d1") for k in ("pump", "model") for n in names]
    model = Twice()

    asyncio.run(Drafting(Limited(model, 1), QUESTIONS, ["en"], things).best())

    repairs = [t for s, t in model.asked if s == "Plan" and "Draft:" in t]
    assert repairs
    assert "by the same names" in repairs[0]
    assert "Model and Pump: p-1, p-2, p-3" in repairs[0]
