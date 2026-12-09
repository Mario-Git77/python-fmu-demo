/*
 * Feder-Masse-Daempfer m*x'' + c*x' + k*x = F, als JavaScript-Nachbau der FMU.
 *
 * Gleiche Rechenvorschrift wie src/spring_mass_damper.py und src/scenarios.py:
 * RK4 mit ueber den Schritt konstanter Kraft (Zero-Order-Hold), dt = 1 ms.
 * Die Rechenoperationen stehen in derselben Reihenfolge wie in Python, damit die
 * Ergebnisse bis auf Rundungsunterschiede gleich sind. webapp/model.test.js prueft
 * das gegen tests/reference_output.csv (dieselbe Referenz, gegen die die FMU geprueft wird).
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    root.SmdModel = api;
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const DT = 0.001;
  const T_END = 10.0;
  const OUTPUT_STRIDE = 10;

  const DEFAULT_PARAMETERS = { m: 1.0, c: 0.4, k: 4.0 };

  function checkParameters(p) {
    if (!(p.m > 0.0)) throw new RangeError("Masse m muss positiv sein");
    if (p.c < 0.0 || p.k < 0.0) {
      throw new RangeError("Daempfung c und Steifigkeit k duerfen nicht negativ sein");
    }
  }

  function derivative(p, x, v, force) {
    return [v, (force - p.c * v - p.k * x) / p.m];
  }

  /** Ein RK4-Schritt, veraendert state {x, v}. */
  function step(p, state, force, dt) {
    const [k1x, k1v] = derivative(p, state.x, state.v, force);
    const [k2x, k2v] = derivative(p, state.x + 0.5 * dt * k1x, state.v + 0.5 * dt * k1v, force);
    const [k3x, k3v] = derivative(p, state.x + 0.5 * dt * k2x, state.v + 0.5 * dt * k2v, force);
    const [k4x, k4v] = derivative(p, state.x + dt * k3x, state.v + dt * k3v, force);
    state.x += (dt / 6.0) * (k1x + 2.0 * k2x + 2.0 * k3x + k4x);
    state.v += (dt / 6.0) * (k1v + 2.0 * k2v + 2.0 * k3v + k4v);
  }

  /** Sprung auf amplitude zum Zeitpunkt t0. */
  function stepInput(amplitude, t0) {
    return (t) => (t >= t0 ? amplitude : 0.0);
  }

  /** Sinus mit amplitude und Frequenz freq [Hz]. */
  function sineInput(amplitude, freq) {
    return (t) => amplitude * Math.sin(2.0 * Math.PI * freq * t);
  }

  // Dieselben vier Szenarien wie in src/scenarios.py
  const SCENARIOS = {
    step: { input: { type: "step", amplitude: 1.0, t0: 1.0 }, params: DEFAULT_PARAMETERS },
    sine: { input: { type: "sine", amplitude: 2.0, freq: 0.5 }, params: DEFAULT_PARAMETERS },
    step_stiff: {
      input: { type: "step", amplitude: 1.0, t0: 1.0 },
      params: { m: 2.0, c: 1.5, k: 10.0 },
    },
    sine_overdamped: {
      input: { type: "sine", amplitude: 2.0, freq: 0.5 },
      params: { m: 0.5, c: 5.0, k: 2.0 },
    },
  };

  function inputFunction(input) {
    return input.type === "step"
      ? stepInput(input.amplitude, input.t0)
      : sineInput(input.amplitude, input.freq);
  }

  /**
   * Simuliert wie scenarios.simulate(): Startzustand x = v = 0, Ausgabe alle
   * OUTPUT_STRIDE Schritte. Rueckgabe: {t, F, x, v} als Arrays.
   */
  function simulate(params, forceAt, options = {}) {
    checkParameters(params);
    const dt = options.dt ?? DT;
    const tEnd = options.tEnd ?? T_END;
    const stride = options.stride ?? OUTPUT_STRIDE;
    const nSteps = Math.round(tEnd / dt);
    const state = { x: 0.0, v: 0.0 };
    const out = { t: [0.0], F: [forceAt(0.0)], x: [state.x], v: [state.v] };
    for (let i = 0; i < nSteps; i++) {
      step(params, state, forceAt(i * dt), dt);
      if ((i + 1) % stride === 0) {
        const t = (i + 1) * dt;
        out.t.push(t);
        out.F.push(forceAt(t));
        out.x.push(state.x);
        out.v.push(state.v);
      }
    }
    return out;
  }

  /** Kennwerte: Eigenkreisfrequenz, Daempfungsgrad, gedaempfte Eigenfrequenz. */
  function characteristics(p) {
    const omega0 = Math.sqrt(p.k / p.m);
    const zeta = p.k > 0 ? p.c / (2.0 * Math.sqrt(p.k * p.m)) : Infinity;
    const fd = zeta < 1 ? (omega0 * Math.sqrt(1 - zeta * zeta)) / (2.0 * Math.PI) : 0;
    return { omega0, zeta, fd };
  }

  return {
    DT,
    T_END,
    OUTPUT_STRIDE,
    DEFAULT_PARAMETERS,
    SCENARIOS,
    stepInput,
    sineInput,
    inputFunction,
    simulate,
    characteristics,
  };
});
