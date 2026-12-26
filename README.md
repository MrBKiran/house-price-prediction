# Dynamic House Price Prediction

**Live page:** https://mrbkiran.github.io/house-price-prediction/

## What it does

This project estimates what a home in Ames, Iowa would have sold for between 2006 and 2010, from details such as neighbourhood, living area, quality and age. It gives a 90% range around the estimate, and lets you compare two versions of a home.

The data is historical, so it is not a valuation of a home today.

## Architecture

The models are trained on the past and tested on the future: 2006 to 2008 to train, 2009 to size the range, and 2010 to test.

```mermaid
flowchart LR
    txt[("AmesHousing.txt")] --> features["features.py<br/>clean, derive ages"]
    features --> fit["fit.py<br/>median, Ridge, CatBoost"]
    fit --> interval["interval.py<br/>range from 2009 errors"]
    interval --> model[("artifacts/model.joblib")]
    model --> scenario["scenario.py<br/>price one home"]
    scenario --> app["Streamlit app"]
    features --> export["export.py<br/>fit Ridge"]
    export --> json[("docs/data.json")]
    json --> page["Web page<br/>model.js prices in the browser"]
```

| File | What it does |
|---|---|
| `src/house/features.py` | Loads the table and drops facts that are only known at or after a sale |
| `src/house/fit.py` | Compares three models on time-ordered folds and reports on 2010 |
| `src/house/interval.py` | Split-conformal range: the error size that covers 90% of 2009 homes |
| `src/house/scenario.py` | Prices a home and warns when an input is outside the training data |
| `src/house/export.py` | Writes the Ridge model's numbers for the web page |
| `app/streamlit_app.py` | Compare two scenarios |
| `docs/` | The web page: the same Ridge formula in JavaScript |

## Setup (Windows PowerShell, Python 3.11)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m house.fit
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

Tests run offline on generated examples and need no account.

## Data

Download [AmesHousing.txt](https://jse.amstat.org/v19n3/decock/AmesHousing.txt) (De Cock, Journal of Statistics Education 19(3)) to `data/raw/AmesHousing.txt`.

## Results

Train 2006-2008 (1938), calibrate 2009 (648),
test 2010 (341, months 1-7). 3 rows with impossible dates were excluded.

| model | MAE | RMSLE |
|---|---|---|
| median | $52,364 | 0.415 |
| ridge | $14,928 | 0.150 |
| catboost | $14,653 | 0.152 |

`catboost` was picked on time-ordered folds. Nominal 90% interval: ±$32,507, measured
coverage on 2010: 89.7%. p95 latency for one home: 8.4 ms (CPU, Python 3.11.9).
Errors by price band and neighbourhood are in `reports/metrics.json`. Ridge is close to CatBoost and has the lower RMSLE.

Full run record: `reports/metrics.json`.

## Limitations

Historical US dollars for one city, 2006-2010. Not a current valuation. The 2010 data covers only part of the year, and scenario edits are associations.

## Web page

`docs/` is a static page. It runs the Ridge regression model in the browser, with its own 90% range calibrated on 2009 sales.

```
python -m http.server -d docs
```

Then open http://localhost:8000. To refresh the page's data, install `requirements-dev.txt` and run `python -m house.export` with `PYTHONPATH=src`. `tests/test_site.py` checks the page against the Python code and needs Node.
