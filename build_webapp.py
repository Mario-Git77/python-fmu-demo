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
BUILD_DIR = ROOT / "build"
OUTPUT_FILE = BUILD_DIR / "SpringMassDamper-Demo.html"

SCRIPT_TAG = '<script src="model.js"></script>'
VERSION_TAG = '<span id="version">dev</span>'


def build() -> Path:
    """Erzeugt build/SpringMassDamper-Demo.html und gibt den Pfad zurueck."""
    page = (WEBAPP_DIR / "index.html").read_text(encoding="utf-8")
    model = (WEBAPP_DIR / "model.js").read_text(encoding="utf-8")
    if "</script" in model.lower():
        raise ValueError("model.js darf kein '</script' enthalten, sonst bricht das Einbetten")
    for marker in (SCRIPT_TAG, VERSION_TAG):
        if page.count(marker) != 1:
            raise ValueError(f"Marker nicht genau einmal in index.html gefunden: {marker}")

    version = os.environ.get("DEMO_VERSION") or os.environ.get("GITHUB_REF_NAME") or "dev"
    page = page.replace(SCRIPT_TAG, f"<script>\n{model}</script>")
    page = page.replace(VERSION_TAG, f'<span id="version">{html.escape(version)}</span>')

    BUILD_DIR.mkdir(exist_ok=True)
    OUTPUT_FILE.write_text(page, encoding="utf-8")
    return OUTPUT_FILE


if __name__ == "__main__":
    print(f"Web-Demo gebaut: {build()}")
