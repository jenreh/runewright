import pytest
from runewright.evidence import EvidenceError, load_evidence


def test_loads_records_by_id(test_files) -> None:
    records = load_evidence(test_files[1])

    assert records["e1"].document_id == "d1"
    assert records["e1"].checked == "not_needed"


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("{", "line 1"),
        ('{"id": "e1"}', "line 1"),
        (
            '{"id":"e","document_id":"d","kind":"prose","text":"a"}\n' * 2,
            "twice",
        ),
    ],
)
def test_rejects_wrong_records(tmp_path, content, message) -> None:
    path = tmp_path / "evidence.jsonl"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(EvidenceError, match=message):
        load_evidence(path)


def test_reports_a_missing_file(tmp_path) -> None:
    with pytest.raises(EvidenceError, match="cannot be read"):
        load_evidence(tmp_path / "none.jsonl")
