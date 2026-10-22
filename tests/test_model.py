import math

import pytest

from scenarios import DT, SCENARIOS, simulate
from spring_mass_damper import SpringMassDamper


def run(model: SpringMassDamper, force: float, duration: float) -> None:
    for _ in range(round(duration / DT)):
        model.step(force, DT)


def test_zero_input_stays_at_rest():
    model = SpringMassDamper()
    run(model, 0.0, 5.0)
    assert model.x == 0.0
    assert model.v == 0.0


def test_static_deflection_for_constant_force():
    # Nach dem Einschwingen gilt x = F / k.
    model = SpringMassDamper(m=1.0, c=2.0, k=4.0)
    run(model, 2.0, 30.0)
    assert model.x == pytest.approx(2.0 / 4.0, rel=1e-6)
    assert model.v == pytest.approx(0.0, abs=1e-6)


def test_matches_analytical_solution_underdamped():
    m, c, k, force = 1.0, 0.4, 4.0, 1.0
    model = SpringMassDamper(m=m, c=c, k=k)
    t_end = 5.0
    run(model, force, t_end)

    zeta_w0 = c / (2.0 * m)
    wd = math.sqrt(k / m - zeta_w0**2)
    x_static = force / k
    expected = x_static * (
        1.0
        - math.exp(-zeta_w0 * t_end)
        * (math.cos(wd * t_end) + zeta_w0 / wd * math.sin(wd * t_end))
    )
    assert model.x == pytest.approx(expected, abs=1e-9)


def test_undamped_oscillation_conserves_energy():
    model = SpringMassDamper(m=1.0, c=0.0, k=4.0, x=1.0)
    energy_start = 0.5 * model.k * model.x**2 + 0.5 * model.m * model.v**2
    run(model, 0.0, 10.0)
    energy_end = 0.5 * model.k * model.x**2 + 0.5 * model.m * model.v**2
    assert energy_end == pytest.approx(energy_start, rel=1e-9)


@pytest.mark.parametrize("kwargs", [{"m": 0.0}, {"m": -1.0}, {"c": -0.1}, {"k": -1.0}])
def test_invalid_parameters_are_rejected(kwargs):
    with pytest.raises(ValueError):
        SpringMassDamper(**kwargs)


@pytest.mark.parametrize("dt", [0.0, -0.001])
def test_invalid_step_size_is_rejected(dt):
    with pytest.raises(ValueError):
        SpringMassDamper().step(1.0, dt)


@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_scenarios_are_deterministic_and_finite(scenario):
    first = simulate(scenario)
    assert first == simulate(scenario)
    assert all(math.isfinite(x) and math.isfinite(v) for _, _, x, v in first)


@pytest.mark.parametrize("scenario", ["step_stiff", "sine_overdamped"])
def test_parameter_variants_differ_from_default(scenario):
    default = [x for _, _, x, _ in simulate("step" if scenario == "step_stiff" else "sine")]
    variant = [x for _, _, x, _ in simulate(scenario)]
    assert variant != default
