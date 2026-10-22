"""Validiert die Modelica-FMU gegen dieselbe Python-Referenz (Kreuzvalidierung).

Die Referenz stammt aus dem Python-Modell, die FMU aus Modelica/OpenModelica. Gleiche
Ergebnisse belegen damit, dass beide Implementierungen dasselbe System beschreiben.
Die FMU ist Model Exchange: FMPy integriert mit CVode, die Toleranzen sind daher
groesser als bei der Python-FMU.
"""

import sys
from pathlib import Path

import numpy as np
import pytest
from fmpy import simulate_fmu

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests_fmu"))

from fmu_common import load_reference, zero_order_hold_signal  # noqa: E402

from scenarios import DT, OUTPUT_STRIDE, PARAMETERS, SCENARIOS, T_END  # noqa: E402

FMU_FILE = ROOT / "build" / "modelica" / "SpringMassDamperModelica.fmu"

SOLVER_RTOL = 1e-10
RTOL = 1e-5
ATOL = 1e-7


@pytest.fixture(scope="module", autouse=True)
def fmu_exists():
    assert FMU_FILE.exists(), f"Modelica-FMU fehlt, erst mit OpenModelica bauen: {FMU_FILE}"


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_modelica_fmu_matches_python_reference(scenario):
    result = simulate_fmu(
        str(FMU_FILE),
        fmi_type="ModelExchange",
        solver="CVode",
        stop_time=T_END,
        output_interval=DT * OUTPUT_STRIDE,
        relative_tolerance=SOLVER_RTOL,
        record_events=False,
        start_values=PARAMETERS[scenario],
        input=zero_order_hold_signal(scenario),
        output=["x", "v"],
    )
    reference = load_reference(scenario)

    assert len(result["time"]) == len(reference)
    np.testing.assert_allclose(result["time"], reference[:, 0], rtol=0.0, atol=1e-9)
    np.testing.assert_allclose(result["x"], reference[:, 1], rtol=RTOL, atol=ATOL, err_msg="x")
    np.testing.assert_allclose(result["v"], reference[:, 2], rtol=RTOL, atol=ATOL, err_msg="v")
