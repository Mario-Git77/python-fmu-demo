"""Erzeugt tests/reference_output.csv aus dem reinen Python-Modell.

Bewusst ein eigenes Skript und kein Nebeneffekt der Tests: Die Referenz wird nur
auf ausdruecklichen Aufruf neu geschrieben und dann committet. Sonst wuerden die
Tests ihre Soll-Werte bei jedem Lauf selbst ueberschreiben.

Aufruf: python tests/generate_reference.py
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from scenarios import SCENARIOS, simulate  # noqa: E402  pylint: disable=wrong-import-position

REFERENCE_FILE = Path(__file__).with_name("reference_output.csv")


def write_reference(path: Path = REFERENCE_FILE) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["scenario", "t", "F", "x", "v"])
        for scenario in SCENARIOS:
            for t, force, x, v in simulate(scenario):
                writer.writerow([scenario, repr(t), repr(force), repr(x), repr(v)])


if __name__ == "__main__":
    write_reference()
    print(f"Referenz geschrieben: {REFERENCE_FILE}")
