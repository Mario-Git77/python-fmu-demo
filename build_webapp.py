"""Baut die Web-Demo als einzelne HTML-Datei nach build/. Lokal und in der CI lauffaehig.

Bettet webapp/model.js in webapp/index.html ein, damit die Seite ohne weitere
Dateien und ohne Internet funktioniert. Die Version kommt aus DEMO_VERSION oder
GITHUB_REF_NAME (Tag im Release-Workflow), sonst "dev".

Aufruf: python build_webapp.py
"""

import html
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEBAPP_DIR = ROOT / "webapp"
MODEL_FILE = WEBAPP_DIR / "model.js"
BUILD_DIR = ROOT / "build"
OUTPUT_FILE = BUILD_DIR / "SpringMassDamper-Demo.html"

VERSION_TAG = '<span id="version">dev</span>'


def release_version() -> str:
    """Version fuer die Ausgabe: DEMO_VERSION, sonst Git-Tag aus der CI, sonst "dev"."""
    return os.environ.get("DEMO_VERSION") or os.environ.get("GITHUB_REF_NAME") or "dev"


def render_page(template: Path, script_tag: str) -> str:
    """Liest template, ersetzt script_tag durch model.js und setzt die Version ein."""
    page = template.read_text(encoding="utf-8")
    model = MODEL_FILE.read_text(encoding="utf-8")
    if "</script" in model.lower():
        raise ValueError("model.js darf kein '</script' enthalten, sonst bricht das Einbetten")
    for marker in (script_tag, VERSION_TAG):
        if page.count(marker) != 1:
            raise ValueError(f"Marker nicht genau einmal in {template.name} gefunden: {marker}")
    page = page.replace(script_tag, f"<script>\n{model}</script>")
    return page.replace(VERSION_TAG, f'<span id="version">{html.escape(release_version())}</span>')


def build() -> Path:
    """Erzeugt build/SpringMassDamper-Demo.html und gibt den Pfad zurueck."""
    page = render_page(WEBAPP_DIR / "index.html", '<script src="model.js"></script>')
    BUILD_DIR.mkdir(exist_ok=True)
    OUTPUT_FILE.write_text(page, encoding="utf-8")
    return OUTPUT_FILE


if __name__ == "__main__":
    print(f"Web-Demo gebaut: {build()}")
