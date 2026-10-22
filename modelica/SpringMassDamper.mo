model SpringMassDamper "Feder-Masse-Daempfer: m*x'' + c*x' + k*x = F"
  parameter Real m(unit = "kg", min = 1e-9) = 1.0 "Masse";
  parameter Real c(unit = "N.s/m", min = 0) = 0.4 "Daempfung";
  parameter Real k(unit = "N/m", min = 0) = 4.0 "Federsteifigkeit";

  input Real F(unit = "N") "Eingangskraft";

  output Real x(unit = "m", start = 0, fixed = true) "Position";
  output Real v(unit = "m/s", start = 0, fixed = true) "Geschwindigkeit";
equation
  der(x) = v;
  m * der(v) = F - c * v - k * x;
  annotation(experiment(StartTime = 0, StopTime = 10, Interval = 0.01));
end SpringMassDamper;
