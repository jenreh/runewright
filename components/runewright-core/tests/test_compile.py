from runewright.ontology import load_ontology, output_model


def test_card_shows_definitions_relations_and_attributes(data, write) -> None:
    card = load_ontology(write(data)).card()

    assert card == (
        "Entity types:\n"
        "- Machine: A machine with a tag. A part is not a machine. Example: pump P-1.\n"
        "- Room: A room.\n"
        "- Other: use this when no type fits.\n"
        "\n"
        "Allowed relations (source -> target). Use no others:\n"
        "- LOCATED_IN: Machine -> Room. The source is inside the target.\n"
        "\n"
        "These are attributes, never entities: Machine.tag, Machine.pressure [bar]"
    )


def test_card_leaves_out_rejected_and_abstract_items(data, write) -> None:
    data["types"][1]["status"] = "rejected"
    data["relations"][0]["status"] = "rejected"
    data["questions"] = []

    card = load_ontology(write(data)).card()

    assert "- Room" not in card
    assert "LOCATED_IN" not in card


def test_schema_closes_types_and_relations(data, write) -> None:
    schema = output_model(load_ontology(write(data))).model_json_schema()

    thing = schema["$defs"]["FoundThing"]
    relation = schema["$defs"]["FoundRelation"]
    assert thing["properties"]["type"]["enum"] == ["Machine", "Room", "Other"]
    assert relation["properties"]["rel_type"]["const"] == "LOCATED_IN"
    assert thing["required"] == ["name", "type", "attributes", "quote"]
    assert thing["additionalProperties"] is False
    assert schema["$defs"]["FoundValue"]["properties"]["name"]["enum"] == [
        "pressure",
        "tag",
    ]


def test_schema_uses_one_value_field_if_value_is_the_only_attribute(
    data, write
) -> None:
    del data["types"][0]["key"]
    data["types"][0]["attributes"] = [{"name": "value", "type": "text"}]

    schema = output_model(load_ontology(write(data))).model_json_schema()

    assert "value" in schema["$defs"]["FoundThing"]["properties"]
    assert "FoundValue" not in schema["$defs"]
