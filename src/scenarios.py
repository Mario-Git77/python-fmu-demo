"""Gemeinsame Simulationsszenarien fuer lokale Tests und FMU-Validierung.

Beide Ebenen muessen exakt dieselben Eingaben, Schrittweite und Dauer verwenden,
sonst ist der Vergleich der Ergebnisse nicht aussagekraeftig.
"""

import math
from collections.abc import Callable

from spring_mass_damper import SpringMassDamper

DT = 0.001  # Solver- bzw. Kommunikationsschrittweite [s]
T_END = 10.0  # Simulationsdauer [s]
OUTPUT_STRIDE = 10  # jeder 10. Schritt wird ausgegeben -> Ausgabeintervall 0.01 s

SCENARIOS: dict[str, Callable[[float], float]] = {
    "step": lambda t: 1.0 if t >= 1.0 else 0.0,
    "sine": lambda t: 2.0 * math.sin(2.0 * math.pi * 0.5 * t),
}


def simulate(scenario: str) -> list[tuple[float, float, float]]:
    """Simuliert ein Szenario mit Standardparametern.

    Rueckgabe: Liste von (t, F, x). Die Kraft F(t_k) wirkt im Schritt von t_k
    nach t_k+DT, x ist die Position am Ende des Ausgabeintervalls.
    """
    force_at = SCENARIOS[scenario]
    model = SpringMassDamper()
    n_steps = round(T_END / DT)
    rows = [(0.0, force_at(0.0), model.x)]
    for i in range(n_steps):
        model.step(force_at(i * DT), DT)
        if (i + 1) % OUTPUT_STRIDE == 0:
            t = (i + 1) * DT
            rows.append((t, force_at(t), model.x))
    return rows
