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


def test_a_condition_in_a_column_header_makes_no_attribute_of_its_own() -> None:
    """A data sheet has one column for each condition, e.g. per cycle time."""
    plan = Plan(types=[_type("Rating", "q1")])
    columns = [
        "scan_cycle_time_40_ms",
        "range_at_24_v",
        "protection_class",
        "iec_61508",
    ]
    details = Details(
        key="",
        attributes=[AttributePlan(name=n, type="number", unit="") for n in columns],
    )

    draft = build_ontology(
        "scanner",
        ["de"],
        [Question(id="q1", text="Which ratings?", priority="must")],
        plan=plan,
        details={"Rating": details},
        answer=_relations(),
        within=set(),
    )

    assert [(a.name, a.type) for a in draft.types[0].attributes] == [
        ("protection_class", "number"),
        ("iec_61508", "number"),
        ("value", "text"),
        ("condition", "text"),
    ]


def test_the_type_that_holds_values_gets_a_value_and_a_condition() -> None:
    """One general type holds every property, also where no table names it."""
    holder = _type("Property", "q1").model_copy(update={"holds_values": True})

    draft = build_ontology(
        "scanner",
        ["de"],
        [Question(id="q1", text="Which data?", priority="must")],
        plan=Plan(types=[holder]),
        details={},
        answer=_relations(),
        within=set(),
    )

    assert [a.name for a in draft.types[0].attributes] == ["value", "condition"]


def test_a_value_is_named_without_its_owner_and_a_main_thing_takes_relations() -> None:
    holder = _type("Property", "q1").model_copy(update={"holds_values": True})
    plan = Plan(types=[_type("Pump", "q1"), holder])

    draft = build_ontology(
        "pumps",
        ["en"],
        [Question(id="q1", text="Which values?", priority="must")],
        plan=plan,
        details={},
        answer=_relations(),
        within=set(),
    )

    pump, value = (t.definition for t in draft.types)
    assert "the name of the value alone" in value
    assert "State that relation too" in pump
    assert "State that relation too" not in value


def test_work_is_defined_so_that_a_verb_names_it_too() -> None:
    """A text says "mount the device", and a reader skips it as not named."""
    plan = Plan(types=[_type("Activity", "q1"), _type("Pump", "q1")])
    details = {
        "Activity": Details(key="", attributes=[], is_work=True),
        "Pump": Details(key="", attributes=[]),
    }

    draft = build_ontology(
        "pumps",
        ["en"],
        [Question(id="q1", text="Which work?", priority="must")],
        plan=plan,
        details=details,
        answer=_relations().model_copy(update={"main": ""}),
        within=set(),
    )

    work, pump = (t.definition for t in draft.types)
    assert work.startswith(plan.types[0].definition)
    assert "only with a verb" in work
    assert pump == plan.types[1].definition


def test_the_only_relation_with_the_main_type_is_kept_without_a_path() -> None:
    plan = Plan(types=[_type(n, "q1") for n in ("Pump", "Room", "Task")])
    answer = RelationsAnswer(
        main="Pump",
        relations=[
            RelationPlan(
                name=name,
                labels=[],
                definition="A relation.",
                pairs=[Pair(source=source, target=target)],
            )
            for name, source, target in [
                ("STANDS_IN", "Pump", "Room"),
                ("HAPPENS_IN", "Task", "Room"),
                ("DONE_ON", "Task", "Pump"),
                ("REPAIRS", "Task", "Pump"),
            ]
        ],
        paths=[
            PathPlan(
                question="q1",
                path=["Pump", "STANDS_IN", "Room", "HAPPENS_IN", "Task"],
            )
        ],
    )

    draft = build_ontology(
        "pumps",
        ["en"],
        [Question(id="q1", text="Which work?", priority="must")],
        plan=plan,
        details={},
        answer=answer,
        within=set(),
    )

    assert [r.name for r in draft.relations] == ["STANDS_IN", "HAPPENS_IN", "REPAIRS"]


def test_a_relation_for_a_frequent_pair_is_kept_without_a_path() -> None:
    plan = Plan(types=[_type(n, "q1") for n in ("Pump", "Room")])
    answer = _relations(["Pump", "LOCATED_IN", "Room"])
    extra = answer.relations[0].model_copy(
        update={"name": "PART_OF", "pairs": [Pair(source="Pump", target="Pump")]}
    )

    def names(frequent: set[frozenset[str]]) -> list[str]:
        draft = build_ontology(
            "pumps",
            ["en"],
            [Question(id="q1", text="Which room?", priority="must")],
            plan=plan,
            details={},
            answer=answer.model_copy(update={"relations": [*answer.relations, extra]}),
            within=set(),
            frequent=frequent,
        )
        return [r.name for r in draft.relations]

    assert names({frozenset(["Pump"])}) == ["LOCATED_IN", "PART_OF"]


def test_work_on_the_main_thing_may_also_be_done_on_its_parts() -> None:
    """Removing the cover is no work on the pump, but the documents tell it often."""
    plan = Plan(types=[_type(n, "q1") for n in ("Pump", "Part", "Danger", "Work")])

    def relation(name: str, source: str, target: str) -> RelationPlan:
        pairs = [Pair(source=source, target=target)]
        return RelationPlan(name=name, labels=[], definition=name, pairs=pairs)

    draft = build_ontology(
        "pumps",
        ["en"],
        [Question(id="q1", text="Which work?", priority="must")],
        plan=plan,
        details={},
        answer=RelationsAnswer(
            main="Pump",
            relations=[
                relation("DONE_ON", "Work", "Pump"),
                relation("NEEDS", "Part", "Work"),
                relation("CAUSES", "Work", "Danger"),
            ],
            paths=[],
        ),
        within=set(),
        work={("Work", "Part"), ("Work", "Danger")},
    )

    assert {r.name: r.pairs for r in draft.relations} == {
        "DONE_ON": [("Work", "Pump"), ("Work", "Part")],
        "NEEDS": [("Part", "Work")],
        "CAUSES": [("Work", "Danger")],
    }


def test_the_main_type_is_also_named_by_a_heading() -> None:
    """A passage about one product often names it only in the heading above."""
    plan = Plan(types=[_type("Pump", "q1"), _type("Activity", "q1")])

    draft = build_ontology(
        "pumps",
        ["en"],
        [Question(id="q1", text="Which work?", priority="must")],
        plan=plan,
        details={},
        answer=_relations().model_copy(update={"main": "Pump"}),
        within=set(),
    )

    pump, work = (t.definition for t in draft.types)
    assert "only the section heading names it" in pump
    assert work == plan.types[1].definition


def test_a_model_code_or_a_size_in_a_header_is_no_attribute() -> None:
    plan = Plan(types=[_type("Unit", "q1")])
    columns = ["srk15_20_25_35", "model_1", "drain_hole_20mm", "pipe_12_7mm", "weight"]
    details = Details(
        key="",
        attributes=[AttributePlan(name=n, type="text", unit="") for n in columns],
    )

    draft = build_ontology(
        "climate",
        ["de"],
        [Question(id="q1", text="Which units?", priority="must")],
        plan=plan,
        details={"Unit": details},
        answer=_relations(),
        within=set(),
    )

    assert [a.name for a in draft.types[0].attributes] == [
        "weight",
        "value",
        "condition",
    ]


def test_a_relation_that_no_path_mentions_is_left_out() -> None:
    """Asked to use every relation, the model makes the paths longer to fit it in."""

    def relation(name: str, source: str, target: str) -> RelationPlan:
        return RelationPlan(
            name=name,
            labels=[],
            definition="x",
            pairs=[Pair(source=source, target=target)],
        )

    answer = RelationsAnswer(
        main="Pump",
        relations=[
            relation("STANDS_IN", "Pump", "Room"),
            relation("SERVES", "Pump", "Room"),  # in no path
            relation("MAINTAINS", "Team", "Pump"),  # the only link of Team
        ],
        paths=[PathPlan(question="q1", path=["Pump", "STANDS_IN", "Room"])],
    )
    plan = Plan(types=[_type("Pump", "q1"), _type("Room", "q1"), _type("Team")])

    draft = build_ontology(
        "demo", ["en"], QUESTIONS, plan=plan, details={}, answer=answer, within=set()
    )

    assert [(r.id, r.name) for r in draft.relations] == [
        ("r01", "STANDS_IN"),
        ("r02", "MAINTAINS"),
    ]


def test_two_types_that_get_the_same_names_lower_the_score() -> None:
    """A device and its model are named alike, so no reading can tell them apart."""
    plan = Plan(types=[_type("Device", "q1"), _type("Model", "q1")])
    where = {"unit": "Device", "model": "Model"}
    names = ["a1", "a2", "a3", "a4"]
    things = [("unit", n, "d1") for n in names] + [
        ("model", n, "d1") for n in names[:3]
    ]

    score = draft_score(plan, where, things, QUESTIONS)

    assert score.overlapping == {("Device", "Model"): ["a1", "a2", "a3"]}
    assert score.value < score.coverage * score.agreement * score.must


def test_types_that_share_a_few_names_are_told_apart() -> None:
    plan = Plan(types=[_type("Part", "q1"), _type("Extra", "q1")])
    where = {"part": "Part", "extra": "Extra"}
    things = [("part", f"p{i}", "d1") for i in range(12)]
    things += [("extra", f"e{i}", "d1") for i in range(9)]
    things += [("extra", f"p{i}", "d1") for i in range(3)]

    score = draft_score(plan, where, things, QUESTIONS)

    assert score.overlapping == {}
