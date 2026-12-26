"""Load the Ames table and derive features without looking at the outcome."""
import pandas as pd

TARGET = "SalePrice"
# identifiers, the outcome, and facts only known at or after the sale
DROP = ["Order", "PID", TARGET, "Sale Type", "Sale Condition", "Yr Sold", "Mo Sold",
        "Year Built", "Year Remod/Add", "Garage Yr Blt"]


def load(path):
    df = pd.read_csv(path, sep="\t", dtype=str, keep_default_na=False)
    missing = [c for c in (TARGET, "Yr Sold", "Year Built", "Year Remod/Add", "Gr Liv Area") if c not in df]
    if missing:
        raise ValueError(f"Missing columns: {missing}. Expected the tab-separated AmesHousing.txt.")
    return parse(df)


def parse(df):
    out = {}
    for c in df.columns:
        s = df[c].astype(str).str.strip()
        num = pd.to_numeric(s.where(~s.isin(["", "NA"])), errors="coerce")
        numeric = c != "MS SubClass" and num.notna().sum() == (~s.isin(["", "NA"])).sum() and num.notna().any()
        # in text columns "NA" means the house lacks the feature; blank means unknown
        out[c] = num if numeric else s.replace({"NA": "None", "": "Unknown"})
    return pd.DataFrame(out)


def engineer(df):
    """Return (features, flags). Garage size stays missing when a garage exists but is unmeasured."""
    age = df["Yr Sold"] - df["Year Built"]
    since = df["Yr Sold"] - df["Year Remod/Add"]
    flags = pd.Series("", index=df.index, dtype=object)
    flags[(age < 0) | (since < 0)] = "built or remodelled after the sale year"
    X = df.drop(columns=[c for c in DROP if c in df])
    X["age_at_sale"] = age.clip(lower=0)
    X["years_since_remodel"] = since.clip(lower=0)
    if "Garage Type" in X and "Garage Area" in X:
        for c in ("Garage Area", "Garage Cars"):  # all-blank columns parse as text
            X[c] = pd.to_numeric(X[c], errors="coerce")
        none = X["Garage Type"] == "None"
        X.loc[none, ["Garage Area", "Garage Cars"]] = 0
    return X, flags
