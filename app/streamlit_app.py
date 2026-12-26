import sys
from pathlib import Path

import joblib
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from house import fit, sample  # noqa: E402
from house.scenario import estimate  # noqa: E402

st.set_page_config(page_title="Ames historical price estimates")
st.title("What would this Ames home have sold for, 2006-2010?")
st.caption("Historical US dollars for one city. Not a current valuation. Edits show associations, not effects.")


@st.cache_resource
def load():
    path = ROOT / "artifacts" / "model.joblib"
    if path.exists():
        return joblib.load(path), False  # only ever load the file this repo trained
    return fit.run(sample.make())[0], True


bundle, synthetic = load()
if synthetic:
    st.warning("No trained model found: demo model fitted on synthetic homes. Run the training command.")
t = bundle["typical"]
with st.form("home"):
    hood = st.selectbox("Neighborhood", bundle["categories"]["Neighborhood"])
    qual = st.slider("Overall quality", 1, 10, int(t["Overall Qual"]))
    age = st.number_input("Age at sale (years)", 0, 200, int(t["age_at_sale"]))
    area = st.number_input("Living area (sq ft)", 100, 10000, int(t["Gr Liv Area"]))
    st.subheader("Scenario B")
    area_b = st.number_input("Living area B (sq ft)", 100, 10000, int(t["Gr Liv Area"]) + 300)
    qual_b = st.slider("Overall quality B", 1, 10, int(t["Overall Qual"]))
    ok = st.form_submit_button("Compare")
if ok:
    base = {"Neighborhood": hood, "age_at_sale": age, "years_since_remodel": min(age, t["years_since_remodel"])}
    for col, label, extra in zip(st.columns(2), ("A", "B"),
                                 ({"Gr Liv Area": area, "Overall Qual": qual},
                                  {"Gr Liv Area": area_b, "Overall Qual": qual_b})):
        r = estimate(bundle, {**base, **extra})
        col.metric(f"Scenario {label}", f"${r['estimate']:,.0f}")
        col.write(f"Illustrative 90% interval: \\${r['lower']:,.0f} to \\${r['upper']:,.0f}")
        for n in r["notes"]:
            col.warning(n)
st.write(f"Measured coverage on the later holdout: {bundle['coverage']:.0%} (target 90%).")
st.plotly_chart(px.histogram(x=bundle["residuals"], labels={"x": "actual minus predicted, USD"}))
