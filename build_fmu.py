"""Baut die FMU aus dem Python-Modell nach build/. Lokal und in der CI lauffaehig.

Aufruf: python build_fmu.py
"""

from pathlib import Path

from pythonfmu.builder import FmuBuilder

ROOT = Path(__file__).resolve().parent
BUILD_DIR = ROOT / "build"
SRC_DIR = ROOT / "src"


def build() -> Path:
    """Loescht alte FMUs in build/ und baut die FMU neu."""
    BUILD_DIR.mkdir(exist_ok=True)
    for old_fmu in BUILD_DIR.glob("*.fmu"):
        old_fmu.unlink()
    return FmuBuilder.build_FMU(
        SRC_DIR / "spring_mass_damper_fmu.py",
        dest=BUILD_DIR,
        project_files=[SRC_DIR / "spring_mass_damper.py"],
    )


if __name__ == "__main__":
    print(f"FMU gebaut: {build()}")
