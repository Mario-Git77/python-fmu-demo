# Architektur: Was passiert in jedem Block

Diese Seite beschreibt jeden Block des Architekturdiagramms aus der [README](../README.md) im Detail. Die Nummern entsprechen der Reihenfolge im Diagramm.

```mermaid
flowchart LR
    subgraph Lokal
        A["1 Python-Modell<br/>src/"] --> B["2 pre-commit:<br/>Ruff, Pylint,<br/>pytest, pip-audit"]
        B --> C["3 git commit / push"]
    end
    subgraph GitHub Action
        C --> D["4 Ruff, Pylint,<br/>pytest, Bandit,<br/>pip-audit"]
        D --> E["5 build_fmu.py<br/>PythonFMU"]
        E --> F["6 tests_fmu/<br/>FMPy-Simulation<br/>vs. Referenz"]
        F -->|Erfolg| G["7 FMU als Artifact"]
    end
```

Der Grundgedanke: Die Rechenlogik gibt es **genau einmal** (`src/spring_mass_damper.py`). Sowohl die lokalen Tests als auch die FMU benutzen dieselbe Klasse. Dadurch zeigt ein Unterschied zwischen Python-Referenz und FMU-Ergebnis nur Probleme im Build- und Simulationsweg an, nicht Unterschiede in der Rechnung.

---

## 1 Python-Modell (`src/`)

**Zweck:** Die fachliche Quelle der Wahrheit. Hier wird entwickelt.

**Was passiert:**

- `spring_mass_damper.py` enthält die Klasse `SpringMassDamper` mit den Zuständen Position `x` und Geschwindigkeit `v` sowie den Parametern `m`, `c`, `k`. Die Methode `step(force, dt)` macht einen RK4-Schritt (Runge-Kutta 4. Ordnung). Die Kraft ist während eines Schritts konstant (Zero-Order-Hold). Ungültige Werte (Masse ≤ 0, negative Dämpfung oder Steifigkeit, Schrittweite ≤ 0) lösen einen `ValueError` aus.
- `scenarios.py` legt fest, **womit** gerechnet wird: Schrittweite `DT = 0.001 s`, Dauer `10 s`, jede 10. Rechnung wird ausgegeben (Ausgabeintervall 0,01 s) sowie vier Szenarien aus Eingangsverlauf und Parametern: `step` (Sprung auf 1 N bei t = 1 s) und `sine` (Sinus 2 N bei 0,5 Hz) mit den Standardparametern (ζ = 0,1), außerdem `step_stiff` (m = 2, c = 1,5, k = 10, ζ ≈ 0,17) und `sine_overdamped` (m = 0,5, c = 5, k = 2, ζ = 2,5, überdämpft). Die Funktion `simulate()` rechnet ein Szenario und liefert Zeilen aus `(t, F, x, v)`.
- `spring_mass_damper_fmu.py` ist ein dünner Wrapper für PythonFMU. Er enthält **keine** Rechenlogik. Er deklariert die FMU-Variablen und ruft in `do_step` das Modell auf.

**Eingang:** Parameter und Kraft `F`. **Ausgang:** Position `x`, Geschwindigkeit `v`.

**Wichtig:** Weil Tests und FMU dieselben Szenarien aus `scenarios.py` benutzen, ändert eine Anpassung dort beide Ebenen gleichzeitig. Die Referenzdatei muss danach neu erzeugt werden.

---

## 2 Lokale Prüfung vor dem Commit (pre-commit)

**Zweck:** Schnelles Feedback, bevor schlechter Code überhaupt ins Repository kommt.

**Was passiert:** Beim `git commit` startet das Framework `pre-commit` (Konfiguration: `.pre-commit-config.yaml`) vier Hooks nacheinander:

| Hook | Prüft | Läuft wann |
|---|---|---|
| Ruff | Stil, Importreihenfolge, typische Fehler in allen Python-Dateien | bei geänderten `.py`-Dateien |
| Pylint | tiefere Code-Analyse für `src/` und `build_fmu.py` | bei geänderten Dateien dort |
| pytest | alle Tests in `tests/` | immer |
| pip-audit | bekannte Sicherheitslücken in den Abhängigkeiten | nur wenn `requirements.txt` geändert wurde |

Schlägt ein Hook fehl, wird der Commit abgebrochen.

**Die Tests in `tests/`:**

- `test_model.py`: Ruhezustand bei Nullanregung, statische Auslenkung `F/k`, Vergleich mit der analytischen Lösung des schwach gedämpften Falls, Energieerhaltung ohne Dämpfung, Ablehnung ungültiger Parameter, Determinismus der Szenarien.
- `test_reference.py`: prüft, dass die committete Referenzdatei noch zum aktuellen Modell passt (mit enger Toleranz, siehe unten).

**Die Referenz:** `tests/reference_output.csv` wird nicht von den Tests geschrieben, sondern vom Skript `tests/generate_reference.py`. Nach einer gewollten Modelländerung führen Sie das aus und committen die neue Datei. So kann ein Test seine eigenen Soll-Werte nicht stillschweigend überschreiben.

**Einrichten:** Der Hook ist nicht automatisch aktiv. Einmal pro Klon `pre-commit install`. Die Hooks nutzen die Tools aus der aktiven Umgebung, das `.venv` muss also aktiviert sein.

**Nicht lokal:** Bandit und die FMU-Validierung laufen nur in der CI.

---

## 3 Commit und Push

**Zweck:** Der Übergang von lokal nach GitHub.

**Was passiert:**

- `git commit` legt eine Version im lokalen Repository an (siehe Block 2 für die vorgeschaltete Prüfung).
- `git push` überträgt die Commits auf den Branch `main` im GitHub-Repository `Mario-Git77/python-fmu-demo`.
- Ein Push auf `main` ist der **Trigger** für die GitHub Action. Pushes auf andere Branches lösen sie nicht aus (`on: push: branches: [main]`).

**Nicht im Repo:** `.venv/`, `build/` (also die gebaute FMU), `*.fmu`, Caches. Das regelt `.gitignore`.

---

## 4 Checks in der GitHub Action

**Zweck:** Dieselben Qualitätsprüfungen noch einmal auf einer sauberen Maschine, zuzüglich der langsameren Security-Analyse. Das fängt Fälle ab, in denen jemand den lokalen Hook nicht installiert oder umgangen hat.

**Was passiert:** Die Datei `.github/workflows/build-fmu.yml` definiert einen Job `build-and-test` auf `ubuntu-latest`. Er läuft in dieser Reihenfolge, ein fehlschlagender Schritt bricht alle folgenden ab:

1. **Checkout:** Der Code wird auf die frische Maschine geladen.
2. **Python 3.11** wird eingerichtet.
3. **Abhängigkeiten:** `pip install -r requirements.txt` (alle Versionen sind gepinnt).
4. **Ruff**, danach **Pylint**.
5. **pytest `tests/`:** dieselben Unit-Tests wie lokal, auf Linux.
6. **Bandit:** statische Sicherheitsanalyse von `src/` und `build_fmu.py`. Tests und Build-Ordner sind in `pyproject.toml` ausgenommen.
7. **pip-audit:** Abhängigkeiten gegen bekannte Schwachstellen.

**Hinweis zu Plattformunterschieden:** Der erste CI-Lauf schlug fehl, weil die mathematische Bibliothek von Linux `sin` um ein letztes Bit anders berechnet als Windows. Deshalb vergleichen `test_reference.py` und die FMU-Validierung mit Toleranzen und nicht auf exakte Gleichheit.

---

## 5 FMU bauen (`build_fmu.py`)

**Zweck:** Aus dem Python-Code ein austauschbares FMI-2.0-Modul machen.

**Was passiert:**

- `build_fmu.py` löscht alte FMUs in `build/` und ruft den PythonFMU-Builder mit dem Wrapper `spring_mass_damper_fmu.py` und der Projektdatei `spring_mass_damper.py` auf.
- Ergebnis ist `build/SpringMassDamperFmu.fmu`. Eine FMU ist im Kern eine ZIP-Datei mit:
  - `modelDescription.xml`: beschreibt Variablen und Fähigkeiten. Hier `m`, `c`, `k` (Parameter, tunable), `F` (Eingang), `x` und `v` (Ausgänge). Modus Co-Simulation, variable Kommunikationsschrittweite erlaubt, Interpolation der Eingänge nicht (`canInterpolateInputs="false"`).
  - `binaries/win64` und `binaries/linux64`: der Loader für beide Plattformen.
  - `resources/`: Ihre beiden Python-Dateien und die PythonFMU-Laufzeit.
- **Zur Laufzeit** startet die FMU den Python-Interpreter des Zielrechners (`needsExecutionTool="true"`). Dort muss also Python installiert sein.

**Lebenszyklus im Wrapper:** Parameter werden gesetzt, dann `exit_initialization_mode` (erzeugt das Modell mit den gesetzten Parametern), danach wiederholt `do_step(t, dt)`. Jeder Schritt ruft `SpringMassDamper.step(F, dt)` und aktualisiert `x` und `v`.

**Dieselbe Datei lokal und in der CI:** Das Skript hat keine plattformabhängigen Teile.

---

## 6 FMU validieren (`tests_fmu/`)

**Zweck:** Beweisen, dass die gebaute FMU dasselbe berechnet wie der reine Python-Code (Äquivalenztest). Das ist der Kern der Pipeline.

**Was passiert** in `tests_fmu/test_fmu.py`, je Szenario (vier Stück, siehe Block 1):

1. Die Eingangskraft wird auf dem Raster von 1 ms als Signal aufgebaut, identisch zum Python-Lauf.
2. Die Parameter `m`, `c`, `k` des Szenarios werden der FMU als Startwerte mitgegeben.
3. **FMPy** lädt die FMU und simuliert 10 s. Bei Co-Simulation ist in FMPy das `output_interval` die Kommunikationsschrittweite, deshalb wird mit `DT` simuliert und die Ausgabe danach auf jeden 10. Punkt ausgedünnt (`step_size` wirkt nur bei Model Exchange).
4. Der Vergleich mit `tests/reference_output.csv` prüft die Zeitachse (`atol=1e-9`) sowie Position `x` und Geschwindigkeit `v` (je `rtol=1e-6`, `atol=1e-9`) mit `numpy.testing.assert_allclose`.
5. Fehlt die FMU, bricht der Test mit einem Hinweis ab. Weicht ein Wert zu stark ab, ist die Pipeline rot, auch wenn der Build selbst funktioniert hat.

**Getestete Absicherung (lokal geprüft):**

- Eine bewusst manipulierte Referenz für `v` lässt den Test fehlschlagen.
- Werden die Parameter nicht an die FMU übergeben, scheitern die beiden Parameter-Varianten. Die FMU übernimmt die Parameter also tatsächlich.

**Grenzen des MVP:**

- Pro Szenario sind die Parameter fest gewählt. Es gibt keine zufälligen oder systematisch variierten Parameter.
- Es werden vier Szenarien geprüft. Das belegt die Machbarkeit und die Parameterübergabe, nicht die vollständige Korrektheit.
- Nicht geprüft werden Anfangszustände ungleich 0, Parameteränderungen mitten in der Simulation und andere Schrittweiten.

---

## 7 FMU als Artifact

**Zweck:** Das geprüfte Ergebnis als Download bereitstellen.

**Was passiert:** Der letzte Schritt `actions/upload-artifact@v4` läuft nur bei `if: success()`, also nur wenn **alle** vorherigen Schritte bestanden haben. Er lädt `build/*.fmu` als Artifact `model-fmu` hoch.

**Abholen:** GitHub → Tab *Actions* → den Lauf anklicken → unten bei *Artifacts* `model-fmu`. Man erhält eine ZIP-Datei, in der die `.fmu` liegt. GitHub bewahrt Artifacts standardmäßig 90 Tage auf.

**Zweiter Weg: Modelica statt Python.** Block 1 und 5 lassen sich austauschen, Block 6 und 7 bleiben gleich, weil FMPy jede FMI-konforme FMU prüfen kann:

- Block 1: `modelica/SpringMassDamper.mo` statt Python-Klasse.
- Block 5: OpenModelica (`omc`, Docker-Image) baut mit `build_fmu.mos` eine eigenständige Model-Exchange-FMU in C.
- Block 6: `tests_fmu_modelica/` simuliert sie mit FMPy (CVode) und vergleicht mit **derselben Python-Referenz**. Dadurch prüfen sich beide Implementierungen gegenseitig.
- Block 7: Artifact `model-fmu-modelica`.

Weil Python und Modelica verschiedene Integratoren benutzen, sind die Toleranzen hier größer, und die Eingangskraft wird als Folge von Sprüngen übergeben, damit sie pro Schritt konstant bleibt. Bis zu einer Solver-Toleranz von `1e-12` sinkt die Abweichung zur Referenz auf unter `2e-8`. Details stehen in der README.

**Hinweis:** Das Artifact ist ein Build-Ergebnis und keine Release-Version. Für versionierte Veröffentlichungen wären GitHub Releases oder ein Paket-Register der nächste Schritt.
