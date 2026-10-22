import csv

from generate_reference import REFERENCE_FILE
from scenarios import SCENARIOS, simulate


def test_committed_reference_matches_current_model():
    """Verhindert eine veraltete Referenz: Modelländerung ohne Neuerzeugung faellt auf."""
    assert REFERENCE_FILE.exists(), "Referenz fehlt: python tests/generate_reference.py"
    with REFERENCE_FILE.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    expected = [
        (name, t, force, x) for name in SCENARIOS for t, force, x in simulate(name)
    ]
    assert len(rows) == len(expected)
    for row, (name, t, force, x) in zip(rows, expected, strict=True):
        assert row["scenario"] == name
        assert float(row["t"]) == t
        assert float(row["F"]) == force
        assert float(row["x"]) == x
