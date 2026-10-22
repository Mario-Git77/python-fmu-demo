"""PythonFMU-Wrapper um das Feder-Masse-Daempfer-Modell (FMI 2.0, Co-Simulation)."""

from pythonfmu import Fmi2Causality, Fmi2Slave, Fmi2Variability, Real

from spring_mass_damper import SpringMassDamper


class SpringMassDamperFmu(Fmi2Slave):
    """Duenner Wrapper: die gesamte Rechenlogik liegt in SpringMassDamper."""

    author = "FMU Demo"
    description = "Feder-Masse-Daempfer: m*x'' + c*x' + k*x = F"

    # Die Variablennamen sind das FMU-Interface (F = Kraft), daher keine snake_case-Pruefung.
    # pylint: disable=invalid-name
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.m = 1.0
        self.c = 0.4
        self.k = 4.0
        self.F = 0.0
        self.x = 0.0
        self.v = 0.0
        self._model = SpringMassDamper()

        parameter = {"causality": Fmi2Causality.parameter, "variability": Fmi2Variability.tunable}
        self.register_variable(Real("m", start=self.m, **parameter))
        self.register_variable(Real("c", start=self.c, **parameter))
        self.register_variable(Real("k", start=self.k, **parameter))
        self.register_variable(Real("F", causality=Fmi2Causality.input, start=self.F))
        self.register_variable(Real("x", causality=Fmi2Causality.output))
        self.register_variable(Real("v", causality=Fmi2Causality.output))

    def exit_initialization_mode(self):
        self._model = SpringMassDamper(m=self.m, c=self.c, k=self.k)
        self.x = self._model.x
        self.v = self._model.v

    def do_step(self, current_time, step_size):
        self._model.step(self.F, step_size)
        self.x = self._model.x
        self.v = self._model.v
        return True
