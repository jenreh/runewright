from runewright.ontology import Question, find_problems
from runewright.proposing.assemble import build_ontology, draft_score
from runewright.proposing.domain import (
    AttributePlan,
    Details,
    Pair,
    PathPlan,
    Plan,
    PlannedType,
    RelationPlan,
    RelationsAnswer,
)

QUESTIONS = [Question(id="q1", text="Where is a pump?", priority="must")]


def _type(name: str, *questions: str) -> PlannedType:
    return PlannedType(
        name=name,
        labels=[{"language": "en", "text": name}],
        definition=f"A {name}.",
        confused_with="",
        example="x",
        questions=list(questions),
    )


def _relations(*paths: list[str]) -> RelationsAnswer:
    return RelationsAnswer(
        main="Pump",
        relations=[
            RelationPlan(
                name="located in",
                labels=[{"language": "en", "text": "stands in"}],
                definition="The source is inside the target.",
                pairs=[
                    Pair(source="Pump", target="Room"),
                    Pair(source="Pump", target="Nowhere"),
                ],
            )
        ],
        paths=[PathPlan(question="q1", path=list(p)) for p in paths],
    )


def test_the_draft_follows_the_rules_of_the_format() -> None:
    plan = Plan(types=[_type("pump", "q1"), _type("Room", "q1")])
    details = {
        "Pump": Details(
            key="tag",
            attributes=[
                AttributePlan(name="tag", type="text", unit=""),
                AttributePlan(name="description", type="text", unit=""),
                AttributePlan(name="Max Pressure", type="number", unit="bar"),
            ],
        )
    }
    relations = _relations(["Pump", "LOCATED_IN", "Room"], ["Pump", "DRIVES", "Room"])

    ontology = build_ontology(
        "demo",
        ["en"],
        QUESTIONS,
        plan=plan,
        details=details,
        answer=relations,
        within={"Room"},
    )

    pump, room = ontology.types
    assert (pump.name, pump.key, pump.status) == ("Pump", "tag", "proposed")
    assert [a.name for a in pump.attributes] == [
        "tag",
        "pump_description",
        "max_pressure",
    ]
    assert (room.within, ontology.main) == ("Pump", "Pump")
    assert [(r.name, r.pairs) for r in ontology.relations] == [
        ("LOCATED_IN", [("Pump", "Room")])
    ]
    assert ontology.questions[0].paths == [["Pump", "LOCATED_IN", "Room"]]
    assert [f for f in find_problems(ontology) if f.severity == "error"] == []


def test_the_score_is_coverage_times_agreement_times_must() -> None:
    plan = Plan(types=[_type("Pump", "q1"), _type("Room")])
    where = {"pump": "Pump", "vessel": "Other", "room": "Room", "size": "Value"}
    things = [
        ("pump", "P-1", "a"),
        ("pump", "P-1", "a"),
        ("room", "P-1", "b"),
        ("vessel", "V-1", "b"),
        ("size", "DN50", "b"),
    ]

    score = draft_score(plan, where, things, QUESTIONS)

    assert score.coverage == 3 / 4
    assert score.agreement == 2 / 3
    assert score.must == 1
    assert score.value == score.coverage * score.agreement
    assert score.confused == {"p-1": ["Pump", "Room"]}


def test_names_that_the_format_refuses_are_left_out() -> None:
    plan = Plan(
        types=[_type(n, "q1") for n in ("Pump", "Room", "Chunk", "3D", "Other")]
    )
    details = {
        "Pump": Details(
            key="",
            attributes=[AttributePlan(name="x" * 60, type="text", unit="")],
        )
    }
    answer = _relations()
    reserved = answer.relations[0].model_copy(update={"name": "relates to"})
    answer = answer.model_copy(
        update={"relations": [*answer.relations, reserved], "main": "Chunk"}
    )

    ontology = build_ontology(
        "demo",
        ["en"],
        QUESTIONS,
        plan=plan,
        details=details,
        answer=answer,
        within=set(),
    )

    assert [t.name for t in ontology.types] == ["Pump", "Room"]
    assert ontology.types[0].attributes == []
    assert [r.name for r in ontology.relations] == ["LOCATED_IN"]
    assert ontology.main is None
