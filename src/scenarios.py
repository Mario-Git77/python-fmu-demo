"""Gemeinsame Simulationsszenarien fuer lokale Tests und FMU-Validierung.

Beide Ebenen muessen exakt dieselben Eingaben, Parameter, Schrittweite und Dauer
verwenden, sonst ist der Vergleich der Ergebnisse nicht aussagekraeftig.
"""

import math
from collections.abc import Callable

from spring_mass_damper import SpringMassDamper

DT = 0.001  # Solver- bzw. Kommunikationsschrittweite [s]
T_END = 10.0  # Simulationsdauer [s]
OUTPUT_STRIDE = 10  # jeder 10. Schritt wird ausgegeben -> Ausgabeintervall 0.01 s

DEFAULT_PARAMETERS = {"m": 1.0, "c": 0.4, "k": 4.0}  # schwach gedaempft, zeta = 0.1


def _step(t: float) -> float:
    return 1.0 if t >= 1.0 else 0.0


def _sine(t: float) -> float:
    return 2.0 * math.sin(2.0 * math.pi * 0.5 * t)


# Eingangsverlauf F(t) je Szenario
SCENARIOS: dict[str, Callable[[float], float]] = {
    "step": _step,
    "sine": _sine,
    "step_stiff": _step,
    "sine_overdamped": _sine,
}

# Parameter m, c, k je Szenario. Die Varianten decken andere Dynamik ab als der Standardfall:
# steifer und staerker gedaempft (zeta ~ 0.17) bzw. stark ueberdaempft (zeta = 2.5).
PARAMETERS: dict[str, dict[str, float]] = {
    "step": DEFAULT_PARAMETERS,
    "sine": DEFAULT_PARAMETERS,
    "step_stiff": {"m": 2.0, "c": 1.5, "k": 10.0},
    "sine_overdamped": {"m": 0.5, "c": 5.0, "k": 2.0},
}


def simulate(scenario: str) -> list[tuple[float, float, float, float]]:
    """Simuliert ein Szenario mit seinen Parametern.

    Rueckgabe: Liste von (t, F, x, v). Die Kraft F(t_k) wirkt im Schritt von t_k
    nach t_k+DT, x und v sind Position und Geschwindigkeit am Ende des
    Ausgabeintervalls.
    """
    force_at = SCENARIOS[scenario]
    model = SpringMassDamper(**PARAMETERS[scenario])
    n_steps = round(T_END / DT)
    rows = [(0.0, force_at(0.0), model.x, model.v)]
    for i in range(n_steps):
        model.step(force_at(i * DT), DT)
        if (i + 1) % OUTPUT_STRIDE == 0:
            t = (i + 1) * DT
            rows.append((t, force_at(t), model.x, model.v))
    return rows
