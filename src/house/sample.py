"""Authored synthetic homes for tests and the demo."""
import numpy as np
import pandas as pd


def make(n=600, seed=0):
    rng = np.random.default_rng(seed)
    area = rng.integers(700, 3000, n)
    qual = rng.integers(3, 10, n)
    built = rng.integers(1920, 2006, n)
    garage = rng.random(n) > 0.1
    price = 20000 + 80 * area + 12000 * qual + 200 * (built - 1920) + rng.normal(0, 12000, n)
    return pd.DataFrame({
        "Order": np.arange(n), "PID": np.arange(n),
        "MS SubClass": rng.choice(["020", "060"], n),
        "Neighborhood": rng.choice(["North", "South", "East"], n),
        "Gr Liv Area": area, "Overall Qual": qual, "Year Built": built, "Year Remod/Add": built,
        "Garage Type": np.where(garage, "Attchd", "None"),
        "Garage Cars": np.where(garage, 2, 0), "Garage Area": np.where(garage, 450, 0),
        "Yr Sold": rng.choice([2006, 2007, 2008, 2009, 2010], n), "Mo Sold": rng.integers(1, 13, n),
        "SalePrice": price.round(),
    })
