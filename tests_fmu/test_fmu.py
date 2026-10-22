"""Validiert die gebaute FMU gegen die Python-Referenzwerte (Aequivalenztest)."""

import numpy as np
import pytest
from fmpy import simulate_fmu
from fmu_common import ROOT, input_signal, load_reference

from scenarios import DT, OUTPUT_STRIDE, PARAMETERS, SCENARIOS, T_END

FMU_FILE = ROOT / "build" / "SpringMassDamperFmu.fmu"

RTOL = 1e-6
ATOL = 1e-9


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
        start_values=PARAMETERS[scenario],
        input=input_signal(scenario),
        output=["x", "v"],
    )
    reference = load_reference(scenario)

    assert len(result["time"][::OUTPUT_STRIDE]) == len(reference)
    np.testing.assert_allclose(
        result["time"][::OUTPUT_STRIDE], reference[:, 0], rtol=0.0, atol=1e-9
    )
    np.testing.assert_allclose(
        result["x"][::OUTPUT_STRIDE], reference[:, 1], rtol=RTOL, atol=ATOL, err_msg="x"
    )
    np.testing.assert_allclose(
        result["v"][::OUTPUT_STRIDE], reference[:, 2], rtol=RTOL, atol=ATOL, err_msg="v"
    )
