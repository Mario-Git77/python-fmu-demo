# CI/CD Pipeline: Python zu FMU – Projekt-Prompt für Claude Code

Dieses Dokument ist als direkter Prompt für Claude Code in VS Code gedacht: MVP einer CI/CD-Pipeline, die Python-Code automatisiert in eine FMU (Functional Mock-up Unit) umwandelt, mit Tests auf beiden Ebenen.

## Ziel und Scope des MVP

- Ein Beispiel-Python-Modul (z. B. eine einfache Zustandsgleichung oder ein PT1-Glied) dient als Eingabe.
- Lokal, vor dem Commit, läuft eine Unit-Test-Suite gegen den reinen Python-Code.
- Nach dem Push auf GitHub baut eine GitHub Action automatisiert eine FMU aus diesem Code.
- Die FMU wird anschließend in der Pipeline selbst simuliert und ihre Ausgaben mit den Referenzwerten aus dem Python-Lauf verglichen (Äquivalenztest).
- Ziel ist der Nachweis der prinzipiellen Machbarkeit, nicht Produktionsreife – bewusst minimaler Funktionsumfang.

## Architektur: Ablauf von lokalem Code bis zur getesteten FMU

1. Entwicklung des Python-Modells lokal in VS Code.
2. Lokale Unit-Tests mit Pytest, optional als Pre-Commit-Hook, der den Commit blockiert, wenn Tests fehlschlagen.
3. Git Commit und Push auf GitHub.
4. GitHub Action wird getriggert (on: push).
5. Build-Schritt: Python-Code wird mittels PythonFMU in eine FMU verpackt.
6. Validierungsschritt: Die FMU wird mit FMPy geladen und simuliert.
7. Vergleichsschritt: FMU-Simulationsergebnisse werden gegen die ursprünglichen Python-Referenzwerte geprüft (z. B. mit Toleranzgrenzen).
8. Bei Erfolg: FMU wird als Build-Artefakt in der Action abgelegt (Artifact Upload).

## Repository-Struktur

Empfohlene Struktur: ein `src`-Ordner mit dem Python-Modell, ein `tests`-Ordner mit den lokalen Unit-Tests, ein `.github/workflows`-Ordner mit der Workflow-Datei, sowie ein separater Ordner für die FMU-Validierungstests, etwa `tests_fmu`. Referenzwerte aus dem Python-Lauf werden als Datei, z. B. JSON oder CSV, abgelegt, damit die FMU-Tests sie nachträglich einlesen können.

Welche Datei wofür zuständig ist:

- `.github/workflows/build-fmu.yml`: die zentrale Steuerdatei. GitHub erkennt YAML-Dateien in diesem Ordner automatisch und führt sie beim definierten Trigger (z. B. Push auf main) aus. Hier stehen alle Schritte von Setup über Build bis Test hintereinander – es gibt keine separate Trigger-Datei für die Tests, sie sind einfach ein weiterer Step in derselben Datei.
- `requirements.txt`: listet alle Python-Abhängigkeiten (z. B. pythonfmu, fmpy, pytest, numpy), die sowohl lokal als auch in der Action installiert werden.
- `.gitignore`: legt fest, welche Dateien Git nicht versioniert, typischerweise der virtuelle Environment-Ordner, `__pycache__`, die gebaute FMU-Datei selbst (falls nicht gewünscht) und temporäre Testausgaben.
- `tests/`: lokale Pytest-Unit-Tests auf dem reinen Python-Code, inklusive Erzeugung der Referenzausgaben.
- `tests_fmu/`: ein eigenes Testskript, das die gebaute FMU lädt, simuliert und gegen die Referenzwerte prüft.
- Referenzwerte-Datei (z. B. `reference_output.csv`): wird von den lokalen Tests erzeugt, mit ins Repository committet und von den FMU-Tests als Soll-Werte eingelesen.
- `README.md`: beschreibt kurz Struktur, lokalen Testablauf, FMU-Build und wie der Workflow ausgelöst wird.

Beispiel für die Workflow-Datei:

```yaml
name: Build and Validate FMU

on:
  push:
    branches: [main]

jobs:
  build-and-test:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Build FMU from Python model
        run: python build_fmu.py

      - name: Validate FMU against reference output
        run: pytest tests_fmu/

      - name: Upload FMU artifact
        if: success()
        uses: actions/upload-artifact@v4
        with:
          name: model-fmu
          path: '*.fmu'
```

Entscheidend ist die Reihenfolge der Steps: Der Validate-Schritt läuft erst nach dem Build-Schritt, und GitHub Actions bricht automatisch ab, sobald ein Schritt fehlschlägt – der Upload-Schritt mit `if: success()` wird dann übersprungen.

## Teststrategie: lokale Python-Tests und FMU-Validierungstests

Ebene 1, lokal vor dem Commit: klassische Pytest-Unit-Tests auf den reinen Python-Funktionen, inklusive Grenzwerten und typischer Szenarien. Diese Tests erzeugen zugleich die Referenzausgaben, die später als Soll-Werte für die FMU dienen.

Ebene 2, in der GitHub Action nach dem FMU-Build: ein Simulationslauf der FMU über FMPy mit denselben Eingabeszenarien wie in Ebene 1, anschließend ein automatisierter Vergleich der FMU-Ausgaben mit den gespeicherten Python-Referenzwerten innerhalb definierter Toleranzen. Schlägt dieser Vergleich fehl, gilt die Pipeline als rot, auch wenn der FMU-Build selbst erfolgreich war.

Code-Standard-Checks (bei Python z. B. Ruff, Pylint oder PEP8-Konformität; bei C/C++-nahen Komponenten MISRA) laufen am besten direkt vor dem Commit, als Pre-Commit-Hook zusammen mit den Unit-Tests. Sie sind schnell, geben sofortiges Feedback und verhindern, dass unsauberer Code überhaupt ins Repository gelangt.

Security-Tests sind differenzierter zu betrachten: Ein leichter Abhängigkeits-Scan auf bekannte Schwachstellen, z. B. mit pip-audit, kann ebenfalls lokal vor dem Commit laufen. Umfangreichere statische Sicherheitsanalysen, etwa mit Bandit, gehören eher als zusätzlicher Step in die GitHub Action nach dem Push, da sie länger laufen und den lokalen Commit-Workflow nicht ausbremsen sollen.

## GitHub Actions Workflow: Schritte im Detail

Der Workflow definiert typischerweise folgende Jobs: zunächst Setup (Python-Version festlegen, Dependencies installieren, u. a. pythonfmu und fmpy), danach den Build-Job, der die FMU erzeugt, danach den Test-Job, der die FMU lädt, simuliert und die Ergebnisse vergleicht, und zuletzt einen Artifact-Upload-Schritt, der die fertige FMU-Datei als Download bereitstellt. Jeder Job bricht die Pipeline bei Fehlschlag ab und meldet den Status sichtbar in der Action-Übersicht.

## Konkreter Prompt-Text für Claude Code zur Umsetzung

Der folgende Textblock kann direkt als Aufgabenbeschreibung an Claude Code im VS-Code-Projekt übergeben werden.

```markdown
Erstelle ein neues Python-Projekt als MVP für eine CI/CD-Pipeline, die Python-Code automatisiert in eine FMU (Functional Mock-up Unit) überführt und auf beiden Ebenen testet.

Anforderungen:

1. Lege ein einfaches Python-Modell in src/ an, z. B. ein PT1-Glied oder eine andere simple Zustandsgleichung mit mindestens einem Eingang, einem Ausgang und einem internen Zustand.

2. Schreibe in tests/ Pytest-Unit-Tests für dieses Modell, die typische Szenarien und Grenzwerte abdecken. Die Tests sollen die erzeugten Referenzausgaben zusätzlich als JSON- oder CSV-Datei ablegen, damit sie später als Soll-Werte für die FMU dienen.

3. Richte einen Pre-Commit-Hook ein, der die Pytest-Suite vor jedem Commit ausführt und den Commit bei Fehlschlag blockiert.

4. Baue das Python-Modell mit PythonFMU zu einer FMU. Lege dafür ein Build-Skript an, das lokal und in der CI-Umgebung lauffähig ist.

5. Erstelle einen GitHub-Actions-Workflow in .github/workflows, der bei jedem Push auf main folgende Schritte ausführt: Dependencies installieren (inklusive pythonfmu und fmpy), FMU aus dem Python-Code bauen, FMU mit FMPy laden und mit denselben Szenarien simulieren wie die lokalen Python-Tests, Simulationsergebnisse gegen die gespeicherten Python-Referenzwerte innerhalb definierter Toleranzen vergleichen, bei Erfolg die FMU als Workflow-Artifact hochladen.

6. Schreibe für den FMU-Validierungstest ein eigenes Testskript in tests_fmu/, das die FMU lädt, simuliert und den Vergleich mit den Referenzwerten automatisiert durchführt und bei Abweichung die Pipeline fehlschlagen lässt.

7. Dokumentiere in einer README.md kurz die Projektstruktur, wie man lokal testet, wie man die FMU baut und wie der Workflow ausgelöst wird.

Verwende exakt folgende Repository-Struktur: src/ für das Python-Modell, tests/ für die lokalen Pytest-Unit-Tests inklusive Erzeugung einer Referenzwerte-Datei (z. B. reference_output.csv), tests_fmu/ für das FMU-Validierungsskript, build_fmu.py im Root für den FMU-Build, requirements.txt, .gitignore (virtuelle Environments, __pycache__, temporäre Testausgaben ausschließen) und README.md.

Erstelle den GitHub-Actions-Workflow unter .github/workflows/build-fmu.yml exakt nach folgendem Muster: Trigger bei Push auf main, danach die Schritte Checkout, Python-Setup, Dependencies installieren, FMU bauen (python build_fmu.py), FMU validieren (pytest tests_fmu/), und abschließend bei Erfolg (if: success()) die FMU als Workflow-Artifact hochladen. Die Schritte laufen strikt sequenziell, sodass ein fehlschlagender Schritt die nachfolgenden Schritte abbricht.

Ziel ist ein lauffähiger, minimaler, aber vollständiger Nachweis der Pipeline: lokal getesteter Python-Code zu automatisch gebauter und automatisch validierter FMU.
```

## Architektur-Diagramm

Die folgende Grafik zeigt den gesamten Ablauf von der lokalen Entwicklung bis zum Deployment der FMU als Artifact. Dieses Diagramm sollte bei architektonischen Änderungen am Projekt aktuell gehalten werden.

&#91;embedded content: Architekturübersicht · lokale Checks und GitHub-Action-Pipeline\]

Lokal laufen Unit-Tests, Linting und ein leichter Dependency-Scan vor jedem Commit. Nach dem Push übernimmt die GitHub Action den FMU-Build, die FMU-Validierung gegen die Referenzwerte und einen tieferen Security-Scan, bevor die FMU bei durchgängigem Erfolg als Artifact hochgeladen wird.
