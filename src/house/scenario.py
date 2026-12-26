"""Price a home, flag anything outside the training data, keep lower <= estimate <= upper."""
import pandas as pd


def estimate(bundle, inputs: dict):
    row = {**bundle["typical"], **inputs}
    notes = []
    for c, v in inputs.items():
        if c in bundle["ranges"]:
            lo, hi = bundle["ranges"][c]
            if not lo <= float(v) <= hi:
                notes.append(f"{c}={v} is outside the training range {lo:g}-{hi:g} (extrapolation)")
        elif c in bundle["categories"]:
            if str(v) not in bundle["categories"][c]:
                notes.append(f"{c}={v} was not seen in training")
        else:
            raise ValueError(f"Unknown input: {c}")
    price = float(bundle["model"].predict(pd.DataFrame([row]))[0])
    return {"estimate": price, "lower": max(price - bundle["radius"], 0.0),
            "upper": price + bundle["radius"], "notes": notes}
