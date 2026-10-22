"""Gemeinsame Hilfen der FMU-Validierung (Python- und Modelica-Variante)."""

import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from scenarios import DT, SCENARIOS, T_END  # noqa: E402  pylint: disable=wrong-import-position

REFERENCE_FILE = ROOT / "tests" / "reference_output.csv"


def load_reference(scenario: str) -> np.ndarray:
    """Liefert die Referenz als Array mit den Spalten t, x, v."""
    with REFERENCE_FILE.open(newline="", encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if r["scenario"] == scenario]
    return np.array([(float(r["t"]), float(r["x"]), float(r["v"])) for r in rows])


def input_signal(scenario: str) -> np.ndarray:
    """Eingangssignal F(t) auf dem Solver-Raster, identisch zum Python-Lauf.

    Fuer Co-Simulation: FMPy setzt F(t_k) zu Beginn jedes Kommunikationsschritts.
    """
    force_at = SCENARIOS[scenario]
    times = np.arange(round(T_END / DT) + 1) * DT
    return np.array(
        [(t, force_at(t)) for t in times],
        dtype=[("time", np.double), ("F", np.double)],
    )


def zero_order_hold_signal(scenario: str) -> np.ndarray:
    """Eingangssignal mit konstanter Kraft pro Schritt, wie im Python-Modell.

    F(t_k) wirkt auf [t_k, t_k+DT). Fuer Model Exchange wird die Kraft von FMPy sonst
    linear interpoliert. Ein doppelter Zeitstempel erzeugt in FMPy einen Sprung (Event).
    """
    force_at = SCENARIOS[scenario]
    n_steps = round(T_END / DT)
    forces = [force_at(k * DT) for k in range(n_steps)]

    points = [(0.0, forces[0])]
    for k in range(1, n_steps):
        if forces[k] != forces[k - 1]:
            points.append((k * DT, forces[k - 1]))
            points.append((k * DT, forces[k]))
    points.append((n_steps * DT, forces[-1]))
    return np.array(points, dtype=[("time", np.double), ("F", np.double)])
