# Python zu FMU: CI/CD-Pipeline (MVP)

Minimaler Nachweis, dass sich Python-Code automatisiert in eine FMU (Functional Mock-up Unit, FMI 2.0 Co-Simulation) überführen und auf zwei Ebenen testen lässt. Als Beispiel dient ein Feder-Masse-Dämpfer `m·x'' + c·x' + k·x = F` mit Eingang Kraft `F` und Ausgängen Position `x` und Geschwindigkeit `v`.

## Beispielmodell: Feder-Masse-Dämpfer

Bewegungsgleichung (Position $x$, Geschwindigkeit $v$, Eingangskraft $F$):

$$m\,\ddot{x} + c\,\dot{x} + k\,x = F$$

Als Zustandsgleichung, so wie sie im Code integriert wird (RK4, Schrittweite 1 ms, Kraft pro Schritt konstant):

$$\dot{x} = v \qquad \dot{v} = \frac{F - c\,v - k\,x}{m}$$

| Größe | Bedeutung | Standardwert |
|---|---|---|
| $m$ | Masse | 1 kg |
| $c$ | Dämpfung | 0,4 N·s/m |
| $k$ | Federsteifigkeit | 4 N/m |
| $F$ | Eingang (Kraft) | Szenario |
| $x$, $v$ | Ausgänge (Position, Geschwindigkeit) | Start bei 0 |

Mit diesen Werten ist das System schwach gedämpft: Eigenkreisfrequenz $\omega_0 = \sqrt{k/m} = 2$ rad/s, Dämpfungsgrad $\zeta = c / (2\sqrt{km}) = 0{,}1$. Auf einen Kraftsprung schwingt es deshalb über (ca. 73 %) und pendelt sich langsam auf die statische Auslenkung $x = F/k$ ein.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/behavior_dark.png">
  <img src="docs/behavior_light.png" alt="Sprung- und Sinusantwort des Feder-Masse-Dämpfers: oben der Eingang F, unten die Position x">
</picture>

Die Grafik wird aus dem echten Modell erzeugt (`pip install matplotlib`, dann `python docs/plot_behavior.py`) und zeigt die beiden Szenarien mit den Standardparametern (`step`, `sine`). Die FMU wird zusätzlich mit zwei Parameter-Varianten validiert (`step_stiff`, `sine_overdamped`), und zwar auf Position `x` und Geschwindigkeit `v`.

## Ablauf

```mermaid
flowchart LR
    subgraph Lokal
        A[Python-Modell<br/>src/] --> B[pre-commit:<br/>Ruff, Pylint,<br/>pytest, pip-audit]
        B --> C[git commit / push]
    end
    subgraph GitHub Action
        C --> D[Ruff, Pylint,<br/>pytest, Bandit,<br/>pip-audit]
        D --> E[build_fmu.py<br/>PythonFMU]
        E --> F[tests_fmu/<br/>FMPy-Simulation<br/>vs. Referenz]
        F -->|Erfolg| G[FMU als Artifact]
    end
```

Eine ausführliche Beschreibung jedes Blocks steht in [docs/ARCHITEKTUR.md](docs/ARCHITEKTUR.md).

## Projektstruktur

| Pfad | Zweck |
|---|---|
| `src/spring_mass_damper.py` | Reines Python-Modell (RK4-Integrator), einzige Stelle mit Rechenlogik |
| `src/spring_mass_damper_fmu.py` | Dünner PythonFMU-Wrapper um das Modell |
| `src/scenarios.py` | Gemeinsame Szenarien (Step, Sinus), Schrittweite und Dauer für beide Testebenen |
| `tests/` | Pytest-Unit-Tests auf dem reinen Python-Code |
| `tests/generate_reference.py` | Erzeugt `tests/reference_output.csv` (Soll-Werte für die FMU) |
| `tests_fmu/` | Lädt die gebaute FMU mit FMPy, simuliert und vergleicht mit der Referenz |
| `build_fmu.py` | Baut die FMU nach `build/` |
| `docs/plot_behavior.py` | Erzeugt die Verhaltens-Grafik für die README (`docs/behavior_*.png`) |
| `.github/workflows/build-fmu.yml` | CI-Workflow (Trigger: Push auf `main`) |
| `.pre-commit-config.yaml` | Lokale Hooks vor jedem Commit |
| `requirements.txt` | Gepinnte Abhängigkeiten (lokal und CI) |

## Lokal einrichten (Python 3.11)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pre-commit install
```

`pre-commit install` aktiviert den Hook einmalig pro Klon. Danach blockiert ein Commit, wenn Ruff, Pylint, pytest oder pip-audit fehlschlagen.

## Lokal testen

```powershell
pytest tests          # Unit-Tests auf dem Python-Modell
ruff check .          # Lint
pylint src build_fmu.py
```

### Referenzwerte neu erzeugen

Die Referenz wird bewusst nicht von den Tests überschrieben. Nach einer gewollten Modelländerung:

```powershell
python tests/generate_reference.py
```

und `tests/reference_output.csv` mit committen. `tests/test_reference.py` schlägt fehl, solange die Referenz nicht zum Modell passt.

## FMU bauen und validieren

```powershell
python build_fmu.py   # erzeugt build/SpringMassDamperFmu.fmu
pytest tests_fmu      # simuliert die FMU und vergleicht mit der Referenz
```

Toleranzen: `rtol=1e-6`, `atol=1e-9` (in `tests_fmu/test_fmu.py`).

Hinweise:

- Die FMU enthält Binaries für `win64` und `linux64` und ist damit auf beiden Plattformen nutzbar. Sie ist aber keine eigenständige Binärdatei: Sie startet den Python-Interpreter des Zielrechners (`needsExecutionTool="true"`). Dort muss also Python installiert sein, und die Version sollte zu der passen, mit der gebaut wurde (3.11).
- Bei Co-Simulation ist in FMPy das `output_interval` die Kommunikationsschrittweite (`step_size` gilt nur für Model Exchange). Der Test simuliert daher mit `DT` und dünnt die Ausgabe auf das Referenzraster aus.

## Workflow in GitHub

Jeder Push auf `main` startet `Build and Validate FMU`. Die Schritte laufen strikt nacheinander, ein Fehlschlag bricht die folgenden ab:

1. Checkout, Python 3.11, Abhängigkeiten
2. Ruff, Pylint, Unit-Tests, Bandit, pip-audit
3. FMU bauen (`python build_fmu.py`)
4. FMU validieren (`pytest tests_fmu`)
5. Bei Erfolg: FMU als Artifact `model-fmu` hochladen (Tab *Actions* → Run → *Artifacts*)
