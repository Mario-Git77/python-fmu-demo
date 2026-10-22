import csv

import pytest

from generate_reference import REFERENCE_FILE
from scenarios import SCENARIOS, simulate


def test_committed_reference_matches_current_model():
    """Verhindert eine veraltete Referenz: Modelländerung ohne Neuerzeugung faellt auf."""
    assert REFERENCE_FILE.exists(), "Referenz fehlt: python tests/generate_reference.py"
    with REFERENCE_FILE.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    expected = [
        (name, t, force, x, v) for name in SCENARIOS for t, force, x, v in simulate(name)
    ]
    assert len(rows) == len(expected)
    for row, (name, t, force, x, v) in zip(rows, expected, strict=True):
        assert row["scenario"] == name
        # Enge Toleranz statt Gleichheit: libm (sin) unterscheidet sich zwischen Windows
        # und Linux um wenige ULP.
        assert float(row["t"]) == pytest.approx(t, rel=1e-12, abs=1e-12)
        assert float(row["F"]) == pytest.approx(force, rel=1e-12, abs=1e-12)
        assert float(row["x"]) == pytest.approx(x, rel=1e-9, abs=1e-12)
        assert float(row["v"]) == pytest.approx(v, rel=1e-9, abs=1e-12)
