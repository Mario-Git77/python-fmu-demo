"""Erzeugt die Produktbeschreibung als PDF nach build/. Lokal und in der CI lauffaehig.

Die Vorlage docs/release/beschreibung.html wird mit eingebettetem webapp/model.js
(dasselbe validierte Modell wie in der Web-Demo) von einem Chromium-Browser im
Headless-Modus als PDF gedruckt. Die Beispiel-Diagramme rechnet dabei das Modell.

Browser: Umgebungsvariable CHROME_PATH, sonst Chrome, Chromium oder Edge.

Aufruf: python build_description.py
"""

import os
import shutil
import subprocess  # nosec B404 - startet nur den lokal installierten Browser
import sys
from pathlib import Path

from build_webapp import BUILD_DIR, ROOT, render_page

TEMPLATE = ROOT / "docs" / "release" / "beschreibung.html"
SCRIPT_TAG = '<script src="../../webapp/model.js"></script>'
HTML_FILE = BUILD_DIR / "description" / "beschreibung.html"
PDF_FILE = BUILD_DIR / "SpringMassDamper-Beschreibung.pdf"

BROWSER_NAMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge"]
WINDOWS_BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_browser() -> str:
    """Pfad zu einem Chromium-basierten Browser."""
    if os.environ.get("CHROME_PATH"):
        return os.environ["CHROME_PATH"]
    for name in BROWSER_NAMES:
        found = shutil.which(name)
        if found:
            return found
    for candidate in WINDOWS_BROWSERS:
        if Path(candidate).exists():
            return candidate
    raise FileNotFoundError("Kein Chrome/Chromium/Edge gefunden, CHROME_PATH setzen")


def build() -> Path:
    """Rendert die Vorlage und druckt sie als PDF. Gibt den PDF-Pfad zurueck."""
    HTML_FILE.parent.mkdir(parents=True, exist_ok=True)
    HTML_FILE.write_text(render_page(TEMPLATE, SCRIPT_TAG), encoding="utf-8")
    PDF_FILE.unlink(missing_ok=True)

    command = [
        find_browser(),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        "--virtual-time-budget=10000",
        f"--print-to-pdf={PDF_FILE}",
        HTML_FILE.as_uri(),
    ]
    if sys.platform.startswith("linux"):
        command.insert(1, "--no-sandbox")  # CI-Container ohne Benutzer-Namespaces
    subprocess.run(command, check=True, capture_output=True, timeout=120)  # nosec B603

    if not PDF_FILE.exists() or PDF_FILE.stat().st_size < 10_000:
        raise RuntimeError(f"PDF wurde nicht (vollstaendig) erzeugt: {PDF_FILE}")
    return PDF_FILE


if __name__ == "__main__":
    print(f"Beschreibung gebaut: {build()}")
