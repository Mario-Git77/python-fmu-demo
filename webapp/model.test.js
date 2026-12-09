// Prueft den JavaScript-Nachbau gegen dieselbe Referenz, gegen die auch die FMU geprueft wird.
// Aufruf: node --test webapp/model.test.js
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { test } = require("node:test");

const model = require("./model.js");

const REFERENCE_FILE = path.join(__dirname, "..", "tests", "reference_output.csv");
const RTOL = 1e-9;
const ATOL = 1e-12;

function loadReference() {
  const [header, ...lines] = fs.readFileSync(REFERENCE_FILE, "utf8").trim().split(/\r?\n/);
  assert.deepEqual(header.split(","), ["scenario", "t", "F", "x", "v"]);
  const byScenario = {};
  for (const line of lines) {
    const [scenario, t, F, x, v] = line.split(",");
    (byScenario[scenario] ??= []).push({ t: +t, F: +F, x: +x, v: +v });
  }
  return byScenario;
}

const reference = loadReference();

test("Referenz enthaelt genau die Szenarien des JS-Modells", () => {
  assert.deepEqual(Object.keys(reference).sort(), Object.keys(model.SCENARIOS).sort());
});

for (const [name, scenario] of Object.entries(model.SCENARIOS)) {
  test(`JS-Modell stimmt mit der Referenz ueberein: ${name}`, () => {
    const result = model.simulate(scenario.params, model.inputFunction(scenario.input));
    const ref = reference[name];
    assert.equal(result.t.length, ref.length);

    let maxDev = 0;
    for (let i = 0; i < ref.length; i++) {
      assert.ok(Math.abs(result.t[i] - ref[i].t) <= 1e-9, `t[${i}]`);
      for (const key of ["F", "x", "v"]) {
        const dev = Math.abs(result[key][i] - ref[i][key]);
        maxDev = Math.max(maxDev, dev);
        assert.ok(
          dev <= ATOL + RTOL * Math.abs(ref[i][key]),
          `${key} bei t=${ref[i].t}: JS ${result[key][i]}, Referenz ${ref[i][key]}`,
        );
      }
    }
    console.log(`  ${name}: max. Abweichung ${maxDev.toExponential(2)}`);
  });
}

test("Ungueltige Parameter werden abgelehnt", () => {
  const force = model.stepInput(1, 1);
  assert.throws(() => model.simulate({ m: 0, c: 0.4, k: 4 }, force), RangeError);
  assert.throws(() => model.simulate({ m: 1, c: -1, k: 4 }, force), RangeError);
  assert.throws(() => model.simulate({ m: 1, c: 0.4, k: -4 }, force), RangeError);
});
