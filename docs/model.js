// Ridge regression on log price, exported by src/house/export.py
const House = (() => {
  // Fill everything the form does not ask about with a typical home, and keep related sizes in step.
  function row(m, input) {
    const r = { ...m.typical, ...input };
    const ratio = r["Gr Liv Area"] / m.typical["Gr Liv Area"];
    r["1st Flr SF"] = m.typical["1st Flr SF"] * ratio;
    r["2nd Flr SF"] = m.typical["2nd Flr SF"] * ratio;
    r["Garage Area"] = r["Garage Cars"] * m.garage_area_per_car;
    r.years_since_remodel = Math.min(r.age_at_sale, m.typical.years_since_remodel);
    return r;
  }
  function predict(m, r) {
    let z = m.intercept;
    for (const f of m.numeric) {
      const v = r[f.name] === null || Number.isNaN(Number(r[f.name])) ? f.median : Number(r[f.name]);
      z += (f.coef * (v - f.mean)) / f.scale;
    }
    for (const f of m.categorical) {
      const i = f.values.indexOf(String(r[f.name]));
      if (i >= 0) z += f.coefs[i];
    }
    return Math.expm1(z);
  }
  function estimate(m, input) {
    const price = predict(m, row(m, input));
    const notes = m.numeric.filter((f) => f.name in input && (input[f.name] < f.min || input[f.name] > f.max))
      .map((f) => `${f.name} is outside the range seen in training (${f.min} to ${f.max}), so treat this with caution.`);
    return { price, lower: Math.max(price - m.radius, 0), upper: price + m.radius, notes };
  }
  return { row, predict, estimate };
})();
if (typeof module !== "undefined") module.exports = House;
