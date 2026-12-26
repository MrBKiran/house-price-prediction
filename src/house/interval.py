"""Split-conformal radius from held-back calibration errors."""
import math

import numpy as np


def radius(errors, coverage=0.90):
    e = np.sort(np.abs(np.asarray(errors, float)))
    k = math.ceil(coverage * (len(e) + 1))
    if k > len(e):
        raise ValueError(f"{len(e)} calibration errors is too few for {coverage:.0%} coverage")
    return float(e[k - 1])
