from runewright.reading import Heading, Paragraph, Table, to_evidence


def _records(*blocks, chunk_size=200):
    return to_evidence("d1", list(blocks), chunk_size=chunk_size)


def test_paragraphs_of_one_section_are_joined() -> None:
    records = _records(
        Heading(level=1, text="Pumps"),
        Paragraph(text="One.", page=1),
        Paragraph(text="Two.", page=1),
    )

    (record,) = records
    assert (record.kind, record.section, record.text) == (
        "prose",
        "Pumps",
        "One.\nTwo.",
    )
    assert record.page == 1


def test_a_new_page_starts_a_new_passage() -> None:
    records = _records(Paragraph(text="One.", page=1), Paragraph(text="Two.", page=2))

    assert [(r.text, r.page) for r in records] == [("One.", 1), ("Two.", 2)]


def test_a_heading_starts_a_new_passage_and_keeps_the_path() -> None:
    records = _records(
        Heading(level=1, text="A"),
        Heading(level=2, text="B"),
        Paragraph(text="x"),
        Heading(level=2, text="C"),
        Paragraph(text="y"),
        Heading(level=1, text="D"),
        Paragraph(text="z"),
    )

    assert [r.section for r in records] == ["A > B", "A > C", "D"]


def test_long_text_is_cut_at_sentence_ends() -> None:
    sentence = "The pump runs without any fault in this hall. "

    records = _records(Paragraph(text=sentence * 10))

    assert len(records) > 1
    assert all(len(r.text) <= 200 for r in records)
    assert all(r.text.endswith(".") for r in records)
    assert " ".join(r.text for r in records) == (sentence * 10).strip()


def test_a_word_longer_than_a_passage_is_cut() -> None:
    records = _records(Paragraph(text="x" * 450))

    assert [len(r.text) for r in records] == [200, 200, 50]


def test_a_table_gets_its_own_record_with_rows_and_profile() -> None:
    rows = [["Tag", "Pressure [bar]"], ["P-1", "16"], ["P-2", "10"]]

    records = _records(
        Heading(level=1, text="Data"),
        Paragraph(text="The pumps:"),
        Table(rows=rows, caption="Pumps"),
    )

    table = records[1]
    assert (table.kind, table.section) == ("table", "Data")
    assert table.data["header"] == ["Tag", "Pressure [bar]"]
    assert table.data["rows"] == [["P-1", "16"], ["P-2", "10"]]
    assert table.data["columns"][1]["units"] == ["bar"]
    assert table.text == "Table: Pumps\nTag | Pressure [bar]\nP-1 | 16\nP-2 | 10"


def test_the_model_sees_only_the_first_rows_of_a_long_table() -> None:
    rows = [["Tag"], *([f"P-{i}"] for i in range(5000))]

    (record,) = _records(Table(rows=rows))

    assert record.text.count("\n") == 10
    assert record.text.endswith("(5000 rows in all)")
    assert len(record.data["rows"]) == 5000


def test_ids_are_stable_and_different() -> None:
    blocks = [Paragraph(text="Same."), Heading(level=1, text="A"), Paragraph(text="x")]

    first, second = _records(*blocks), _records(*blocks)

    assert [r.id for r in first] == [r.id for r in second]
    assert len({r.id for r in first}) == 2
    assert first[0].reader


def test_equal_passages_get_different_ids() -> None:
    same = Table(rows=[["Tag"], ["P-1"]])

    records = _records(same, Paragraph(text="x"), same)

    assert len({r.id for r in records}) == 3
