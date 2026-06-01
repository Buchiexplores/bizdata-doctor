"""Date parsing helpers that suppress pandas' per-element format warning."""

from __future__ import annotations

import warnings

import pandas as pd


def to_datetime(series: pd.Series) -> pd.Series:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        return pd.to_datetime(series, errors="coerce")
