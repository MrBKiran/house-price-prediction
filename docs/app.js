const HOODS = { Blmngtn: "Bloomington Heights", Blueste: "Bluestem", BrDale: "Briardale", BrkSide: "Brookside",
  ClearCr: "Clear Creek", CollgCr: "College Creek", Crawfor: "Crawford", Edwards: "Edwards", Gilbert: "Gilbert",
  Greens: "Greens", GrnHill: "Green Hills", IDOTRR: "Iowa DOT and Rail Road", Landmrk: "Landmark", MeadowV: "Meadow Village",
  Mitchel: "Mitchell", NAmes: "North Ames", NPkVill: "Northpark Villa", NWAmes: "Northwest Ames", NoRidge: "Northridge",
  NridgHt: "Northridge Heights", OldTown: "Old Town", SWISU: "South and West of Iowa State", Sawyer: "Sawyer",
  SawyerW: "Sawyer West", Somerst: "Somerset", StoneBr: "Stone Brook", Timber: "Timberland", Veenker: "Veenker" };
const SLIDERS = [["Gr Liv Area", "Living area (sq ft)", 500, 4000, 50], ["Overall Qual", "Overall quality (1 to 10)", 1, 10, 1],
  ["age_at_sale", "Age at sale (years)", 0, 120, 1], ["Total Bsmt SF", "Basement (sq ft)", 0, 3000, 50],
  ["Full Bath", "Full bathrooms", 0, 4, 1], ["Garage Cars", "Garage (cars)", 0, 4, 1], ["Lot Area", "Lot size (sq ft)", 2000, 30000, 500]];
const money = (v) => "$" + Math.round(v).toLocaleString("en-US");

loadData().then((m) => {
  const start = () => Object.fromEntries([["Neighborhood", m.typical.Neighborhood], ...SLIDERS.map(([k]) => [k, Math.round(m.typical[k])])]);
  const homes = { A: start(), B: { ...start(), "Gr Liv Area": m.typical["Gr Liv Area"] + 400, "Overall Qual": m.typical["Overall Qual"] + 1 } };
  const colors = { A: "var(--accent)", B: "var(--s1)" };
  let editing = "A";

  function controls() {
    const home = homes[editing];
    const hoods = m.categorical.find((c) => c.name === "Neighborhood").values;
    const pick = el("select", { onchange: (e) => { home.Neighborhood = e.target.value; render(); } },
      hoods.map((h) => el("option", { value: h }, HOODS[h] || h)).sort((a, b) => a.textContent.localeCompare(b.textContent)));
    pick.value = home.Neighborhood;
    $(".controls").replaceChildren(
      el("div", { class: "row", style: "margin-bottom:16px" },
        ["A", "B"].map((k) => el("button", { type: "button", "aria-pressed": String(k === editing), onclick: () => { editing = k; controls(); } }, "Edit home " + k)),
        el("button", { type: "button", onclick: () => { homes[editing === "A" ? "B" : "A"] = { ...homes[editing] }; render(); } }, "Copy to the other")),
      el("label", {}, "Neighbourhood", pick),
      ...SLIDERS.map(([key, label, min, max, step]) => {
        const out = el("span", {}, home[key].toLocaleString("en-US"));
        return el("label", {}, label + ": ", out, el("input", { type: "range", min, max, step, value: home[key],
          oninput: (e) => { home[key] = Number(e.target.value); out.textContent = home[key].toLocaleString("en-US"); render(); } }));
      }));
  }

  function ruler(results) {
    const W = 640, max = Math.ceil(Math.max(...results.map((r) => r.upper)) / 100000) * 100000;
    const x = (v) => (v / max) * W;
    const svg = sv("svg", { viewBox: `0 0 ${W} 150`, role: "img", "aria-label": "Both estimates and their ranges on one price line" });
    results.forEach((r, i) => {
      const y = 30 + i * 50, k = "AB"[i];
      svg.append(tooltip(sv("rect", { class: "bar", x: x(r.lower), y, width: x(r.upper) - x(r.lower), height: 22, rx: 11, fill: colors[k], opacity: 0.28 }),
        `Home ${k}\n${money(r.lower)} to ${money(r.upper)}`),
      sv("circle", { cx: x(r.price), cy: y + 11, r: 9, fill: colors[k], stroke: "var(--surface)", "stroke-width": 2 }),
      sv("text", { class: "ink", x: x(r.price), y: y - 6, "text-anchor": "middle" }, `${k}  ${money(r.price)}`));
    });
    svg.append(sv("line", { x1: 0, x2: W, y1: 120, y2: 120, stroke: "var(--muted)" }));
    for (let i = 0; i <= 4; i++) {
      const v = (max / 4) * i;
      svg.append(sv("line", { x1: x(v), x2: x(v), y1: 120, y2: 126, stroke: "var(--muted)" }),
        sv("text", { x: x(v), y: 142, "text-anchor": i === 0 ? "start" : i === 4 ? "end" : "middle" }, "$" + Math.round(v / 1000) + "k"));
    }
    return svg;
  }

  function render() {
    const results = ["A", "B"].map((k) => House.estimate(m, homes[k]));
    const gap = results[1].price - results[0].price;
    $("#result").replaceChildren(
      el("div", { class: "row", style: "gap:40px;margin-bottom:24px" }, results.map((r, i) =>
        el("div", {}, el("div", { class: "small muted" }, "Home " + "AB"[i]),
          el("div", { class: "figure", style: `color:${colors["AB"[i]]}` }, money(r.price)),
          el("div", { class: "small" }, `${money(r.lower)} to ${money(r.upper)}`)))),
      el("p", {}, Math.abs(gap) < 1 ? "Both homes get the same estimate." : `Home B is estimated ${money(Math.abs(gap))} ${gap > 0 ? "above" : "below"} home A.`),
      ruler(results),
      ...results.flatMap((r, i) => r.notes.map((n) => el("p", { class: "error" }, `Home ${"AB"[i]}: ${n}`))),
      el("p", { class: "small muted" }, `The bands are 90% ranges. On 2010 sales the true price fell inside them ${Math.round(m.test.coverage * 100)}% of the time.`));
  }

  function residuals() {
    const W = 640, step = 10000, lo = -80000, n = 16;
    const bins = Array(n).fill(0);
    for (const r of m.residuals) bins[Math.min(n - 1, Math.max(0, Math.floor((r - lo) / step)))]++;
    const max = Math.max(...bins);
    const svg = sv("svg", { viewBox: `0 0 ${W} 150`, role: "img", "aria-label": "How far off the 2010 estimates were" });
    bins.forEach((c, i) => {
      const h = (c / max) * 110;
      svg.append(tooltip(sv("rect", { x: (i * W) / n + 1, y: 120 - h, width: W / n - 2, height: h, rx: 3, fill: "var(--accent)" }),
        `${c} homes\n${money(lo + i * step)} to ${money(lo + (i + 1) * step)}`));
    });
    svg.append(sv("line", { x1: 0, x2: W, y1: 120, y2: 120, stroke: "var(--muted)" }),
      sv("text", { x: 0, y: 140 }, "sold for less than estimated"), sv("text", { x: W / 2, y: 140, "text-anchor": "middle" }, "$0"),
      sv("text", { x: W, y: 140, "text-anchor": "end" }, "sold for more"));
    return svg;
  }

  $("#evidence").append(el("h2", {}, "How well it works"),
    el("p", {}, `Trained on 2006 to 2008, ranged on 2009, tested once on ${m.test.homes} sales from 2010. The average miss was ${money(m.test.mae_usd)}.`),
    el("div", { style: "max-width:720px" }, residuals()),
    el("p", { style: "margin-top:12px" }, "This page runs the Ridge regression model, which is close to the CatBoost model in the repository. Prices are historical US dollars for Ames, Iowa. Changing a slider shows an association, not what a renovation would earn."));
  controls();
  render();
});
