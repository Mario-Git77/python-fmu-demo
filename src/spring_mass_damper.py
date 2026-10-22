"""Feder-Masse-Daempfer: m*x'' + c*x' + k*x = F.

Reine Python-Implementierung ohne externe Abhaengigkeiten. Dieselbe Klasse wird
von den lokalen Tests und von der FMU (siehe spring_mass_damper_fmu.py) benutzt,
damit beide Ebenen exakt dieselbe Rechenvorschrift verwenden.
"""

from dataclasses import dataclass


@dataclass
class SpringMassDamper:
    """Zustandsmodell mit Position x und Geschwindigkeit v, Eingang Kraft F."""

    m: float = 1.0
    c: float = 0.4
    k: float = 4.0
    x: float = 0.0
    v: float = 0.0

    def __post_init__(self) -> None:
        if self.m <= 0.0:
            raise ValueError("Masse m muss positiv sein")
        if self.c < 0.0 or self.k < 0.0:
            raise ValueError("Daempfung c und Steifigkeit k duerfen nicht negativ sein")

    def _derivative(self, x: float, v: float, force: float) -> tuple[float, float]:
        """Rechte Seite der Zustandsgleichung: (x', v')."""
        return v, (force - self.c * v - self.k * x) / self.m

    def step(self, force: float, dt: float) -> None:
        """Ein RK4-Schritt mit ueber den Schritt konstanter Kraft (Zero-Order-Hold)."""
        if dt <= 0.0:
            raise ValueError("Schrittweite dt muss positiv sein")
        k1x, k1v = self._derivative(self.x, self.v, force)
        k2x, k2v = self._derivative(self.x + 0.5 * dt * k1x, self.v + 0.5 * dt * k1v, force)
        k3x, k3v = self._derivative(self.x + 0.5 * dt * k2x, self.v + 0.5 * dt * k2v, force)
        k4x, k4v = self._derivative(self.x + dt * k3x, self.v + dt * k3v, force)
        self.x += dt / 6.0 * (k1x + 2.0 * k2x + 2.0 * k3x + k4x)
        self.v += dt / 6.0 * (k1v + 2.0 * k2v + 2.0 * k3v + k4v)
