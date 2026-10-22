"""Validiert die gebaute FMU gegen die Python-Referenzwerte (Aequivalenztest)."""

import csv
import sys
from pathlib import Path

import numpy as np
import pytest
from fmpy import simulate_fmu

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from scenarios import DT, OUTPUT_STRIDE, SCENARIOS, T_END  # noqa: E402  pylint: disable=wrong-import-position

FMU_FILE = ROOT / "build" / "SpringMassDamperFmu.fmu"
REFERENCE_FILE = ROOT / "tests" / "reference_output.csv"

RTOL = 1e-6
ATOL = 1e-9


def load_reference(scenario: str) -> np.ndarray:
    with REFERENCE_FILE.open(newline="", encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if r["scenario"] == scenario]
    return np.array([(float(r["t"]), float(r["x"])) for r in rows])


def input_signal(scenario: str) -> np.ndarray:
    """Eingangssignal F(t) auf dem Solver-Raster, identisch zum Python-Lauf."""
    force_at = SCENARIOS[scenario]
    times = np.arange(round(T_END / DT) + 1) * DT
    return np.array(
        [(t, force_at(t)) for t in times],
        dtype=[("time", np.double), ("F", np.double)],
    )


@pytest.fixture(scope="module", autouse=True)
def fmu_exists():
    assert FMU_FILE.exists(), f"FMU fehlt, erst 'python build_fmu.py' ausfuehren: {FMU_FILE}"


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_fmu_matches_python_reference(scenario):
    # Bei Co-Simulation ist output_interval die Kommunikationsschrittweite (step_size gilt
    # nur fuer Model Exchange). Daher mit DT simulieren und auf das Referenzraster ausduennen.
    result = simulate_fmu(
        str(FMU_FILE),
        stop_time=T_END,
        output_interval=DT,
        input=input_signal(scenario),
        output=["x"],
    )
    time = result["time"][::OUTPUT_STRIDE]
    x = result["x"][::OUTPUT_STRIDE]
    reference = load_reference(scenario)

    assert len(x) == len(reference)
    np.testing.assert_allclose(time, reference[:, 0], rtol=0.0, atol=1e-9)
    np.testing.assert_allclose(x, reference[:, 1], rtol=RTOL, atol=ATOL)
