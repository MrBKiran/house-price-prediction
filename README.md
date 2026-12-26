# Dynamic House Price Prediction

**Live page:** https://mrbkiran.github.io/house-price-prediction/

Estimate historical Ames sale prices with an uncertainty interval and compare two scenarios.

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

## How it works

`CSV or table -> src/house/ (validate, features, model, evaluate) -> app/streamlit_app.py`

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
