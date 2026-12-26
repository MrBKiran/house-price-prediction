"""Export the Ridge model for the web page in docs/ (close to CatBoost, and simple to run in a browser)."""
import json
from pathlib import Path

import numpy as np

from . import features
from .fit import candidates, scores
from .interval import radius


def site_data(df):
    X, flags = features.engineer(df)
    y, year = df[features.TARGET], df["Yr Sold"]
    X, y, year = X[flags == ""], y[flags == ""], year[flags == ""]
    train, calib, test = year <= 2008, year == 2009, year == 2010
    model = candidates(X)["ridge"].fit(X[train], y[train])
    pre, ridge = model.model.named_steps["pre"], model.model.named_steps["m"]
    num, onehot = pre.named_transformers_["num"], pre.named_transformers_["cat"]
    coefs = ridge.coef_.tolist()
    numeric = [{"name": n, "median": float(num[0].statistics_[i]), "mean": float(num[1].mean_[i]),
                "scale": float(num[1].scale_[i]), "coef": coefs[i], "min": float(X[train][n].min()),
                "max": float(X[train][n].max())} for i, n in enumerate(model.num)]
    categorical, at = [], len(model.num)
    for name, values in zip(model.cat, onehot.categories_):
        categorical.append({"name": name, "values": list(values), "coefs": coefs[at:at + len(values)]})
        at += len(values)
    r = radius(y[calib] - model.predict(X[calib]))
    p = model.predict(X[test])
    with_garage = X[train][X[train]["Garage Cars"] > 0]
    typical = {**{c: float(X[train][c].median()) for c in model.num},
               **{c: str(X[train][c].mode()[0]) for c in model.cat}}
    return {
        "intercept": float(ridge.intercept_), "numeric": numeric, "categorical": categorical,
        "typical": typical, "radius": r,
        "garage_area_per_car": float((with_garage["Garage Area"] / with_garage["Garage Cars"]).median()),
        "residuals": [int(v) for v in np.round(y[test] - p)],
        "test": {"homes": int(test.sum()), "coverage": float((np.abs(y[test] - p) <= r).mean()), **scores(y[test], p)},
    }


if __name__ == "__main__":
    data = site_data(features.load("data/raw/AmesHousing.txt"))
    Path("docs/data.json").write_text(json.dumps(data, separators=(",", ":")))
    print("wrote docs/data.json", data["test"], round(data["radius"]))
