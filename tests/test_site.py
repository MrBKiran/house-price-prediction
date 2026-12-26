"""The web page in docs/ must give the same answers as the Python code. Needs Node; skipped without it."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from house import features, sample
from house.export import site_data
from house.fit import candidates

ROOT = Path(__file__).parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="Node is not installed")


def js(expression, data):
    code = ("const M=require('./docs/model.js');const d=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            f"console.log(JSON.stringify({expression}))")
    out = subprocess.run(["node", "-e", code], input=json.dumps(data), capture_output=True, text=True,
                         check=True, cwd=ROOT)
    return json.loads(out.stdout)


def test_browser_prices_match_python():
    df = sample.make(400)
    X, flags = features.engineer(df)
    keep = flags == ""
    X, y, year = X[keep], df[features.TARGET][keep], df["Yr Sold"][keep]
    model = candidates(X)["ridge"].fit(X[year <= 2008], y[year <= 2008])
    test = X[year == 2010]
    data = site_data(df)
    rows = json.loads(test.to_json(orient="records"))
    got = js("d.rows.map(r => M.predict(d.m, r))", {"m": data, "rows": rows})
    assert got == pytest.approx(model.predict(test).tolist(), rel=1e-9)
    out = js("M.estimate(d, {'Gr Liv Area': 99999})", data)
    assert out["lower"] <= out["price"] <= out["upper"] and len(out["notes"]) == 1
