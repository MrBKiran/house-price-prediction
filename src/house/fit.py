"""Time-ordered fit: tune on 2006-2008, calibrate on 2009, evaluate once on 2010."""
import argparse
import json
import platform
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from . import features
from .interval import radius


class LogPrice:
    """Fit on log1p(price), answer in dollars."""

    def __init__(self, model):
        self.model = model

    def fit(self, X, y):
        self.num = list(X.select_dtypes("number").columns)
        self.cat = [c for c in X.columns if c not in self.num]
        self.model.fit(self._x(X), np.log1p(y))
        return self

    def _x(self, X):
        return X[self.num + self.cat].astype({c: str for c in self.cat})

    def predict(self, X):
        return np.expm1(self.model.predict(self._x(X)))


def candidates(X):
    num = list(X.select_dtypes("number").columns)
    cat = [c for c in X.columns if c not in num]
    ridge = Pipeline([("pre", ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), num),
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat)])), ("m", Ridge(alpha=10))])
    boost = CatBoostRegressor(depth=4, iterations=800, learning_rate=0.05, cat_features=cat,
                              random_seed=42, verbose=False, allow_writing_files=False)
    return {"median": LogPrice(DummyRegressor(strategy="median")), "ridge": LogPrice(ridge),
            "catboost": LogPrice(boost)}


def scores(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    return {"mae_usd": float(np.abs(y - p).mean()),
            "rmsle": float(np.sqrt(np.mean((np.log1p(y) - np.log1p(p)) ** 2)))}


def run(df, artifacts=None, report=None):
    X, flags = features.engineer(df)
    y, year = df[features.TARGET], df["Yr Sold"]
    X, y, year = X[flags == ""], y[flags == ""], year[flags == ""]
    train, calib, test = year <= 2008, year == 2009, year == 2010
    folds = [(year <= 2006, year == 2007), (year <= 2007, year == 2008)]
    cv = {}
    for name in candidates(X):
        maes = []
        for tr, va in folds:
            m = candidates(X)[name].fit(X[tr], y[tr])
            maes.append(scores(y[va], m.predict(X[va]))["mae_usd"])
        cv[name] = float(np.mean(maes))
    chosen = min(cv, key=cv.get)
    models = {k: m.fit(X[train], y[train]) for k, m in candidates(X).items()}
    model = models[chosen]
    r = radius(y[calib] - model.predict(X[calib]))
    p = model.predict(X[test])
    covered = (np.abs(y[test] - p) <= r)
    by = lambda key: {str(k): {"homes": int(len(g)), "mae_usd": float(g.err.mean()),
                               "coverage": float(g.covered.mean())}
                      for k, g in pd.DataFrame({"k": key, "err": np.abs(y[test] - p),
                                                "covered": covered}).groupby("k", observed=True)}
    times = []
    for _ in range(100):
        t = time.perf_counter()
        model.predict(X[test].head(1))
        times.append((time.perf_counter() - t) * 1000)
    months = sorted(int(m) for m in df.loc[y[test].index, "Mo Sold"].unique()) if "Mo Sold" in df else []
    out = {
        "rows": {"train_2006_2008": int(train.sum()), "calibrate_2009": int(calib.sum()),
                 "test_2010": int(test.sum()), "flagged_dates": int((flags != "").sum())},
        "test_months": months,
        "repeat_properties": int(df["PID"].duplicated().sum()) if "PID" in df else None,
        "cv_mae_usd": cv, "chosen": chosen,
        "test": {k: scores(y[test], m.predict(X[test])) for k, m in models.items()},
        "interval": {"nominal": 0.90, "radius_usd": r, "mean_width_usd": 2 * r,
                     "coverage_2010": float(covered.mean())},
        "by_price_quintile": by(pd.qcut(y[test], 5, labels=["Q1 (cheapest)", "Q2", "Q3", "Q4", "Q5"])),
        "by_neighborhood": by(X.loc[test, "Neighborhood"]),
        "latency_ms_p95_single_home": float(np.percentile(times, 95)),
        "device": f"CPU, Python {platform.python_version()}",
    }
    num = model.num
    bundle = {
        "model": model, "radius": r,
        "ranges": {c: (float(X[train][c].min()), float(X[train][c].max())) for c in num},
        "categories": {c: sorted(X[train][c].astype(str).unique()) for c in model.cat},
        "typical": {**{c: float(X[train][c].median()) for c in num},
                    **{c: X[train][c].mode()[0] for c in model.cat}},
        "residuals": (y[test] - p).round().tolist(), "coverage": out["interval"]["coverage_2010"],
    }
    if artifacts:
        Path(artifacts).mkdir(parents=True, exist_ok=True)
        joblib.dump(bundle, Path(artifacts) / "model.joblib")
    if report:
        Path(report).parent.mkdir(parents=True, exist_ok=True)
        Path(report).write_text(json.dumps(out, indent=2))
    return bundle, out


if __name__ == "__main__":
    from house.fit import run as _run  # so the pickle refers to house.fit, not __main__

    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/raw/AmesHousing.txt")
    a = ap.parse_args()
    if not Path(a.data).exists():
        raise SystemExit(f"{a.data} not found. Download it first (see README, 'Data').")
    _, result = _run(features.load(a.data), "artifacts", "reports/metrics.json")
    print(json.dumps({k: result[k] for k in ("rows", "test_months", "cv_mae_usd", "chosen", "test", "interval")}, indent=2))
