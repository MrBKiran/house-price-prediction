import pandas as pd
import pytest

from house import features, fit, sample
from house.interval import radius
from house.scenario import estimate


def test_radius_uses_conformal_rank():
    assert radius(range(1, 101)) == 91  # ceil(0.9 * 101)
    with pytest.raises(ValueError):
        radius([1, 2, 3])


def test_dates_and_missing_garage():
    raw = pd.DataFrame({"Yr Sold": ["2008", "2008"], "Year Built": ["2010", "1990"],
                        "Year Remod/Add": ["2010", "1990"], "Garage Type": ["NA", "Attchd"],
                        "Garage Area": ["NA", ""], "Garage Cars": ["NA", ""], "SalePrice": ["1", "2"]})
    X, flags = features.engineer(features.parse(raw))
    assert "after the sale year" in flags[0] and flags[1] == ""
    assert X["Garage Area"][0] == 0 and pd.isna(X["Garage Area"][1])


def test_calibration_rows_never_fit_and_scenarios():
    df = sample.make(300)
    bundle, out = fit.run(df)
    shifted = df.copy()
    shifted.loc[shifted["Yr Sold"] >= 2009, "SalePrice"] *= 3
    same = estimate(fit.run(shifted)[0], {"Gr Liv Area": 1500})["estimate"]
    r = estimate(bundle, {"Gr Liv Area": 1500})
    assert same == pytest.approx(r["estimate"])
    assert r["lower"] <= r["estimate"] <= r["upper"]
    odd = estimate(bundle, {"Neighborhood": "Mars", "Gr Liv Area": 99999})
    assert len(odd["notes"]) == 2
