"""Dataset and column profiling (PRD §6.1, profile command)."""

from __future__ import annotations

import warnings

import pandas as pd

from ..checks.completeness import null_mask
from ..utils.patterns import is_email, is_phone, is_url
from .models import ColumnProfile, DatasetProfile


def _maybe_datetime_ratio(sample: pd.Series) -> float:
    """Fraction of values parseable as dates, without pandas' noisy format warning."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        return pd.to_datetime(sample, errors="coerce").notna().mean()


def _infer_semantic_type(series: pd.Series) -> str:
    non_null = series[~null_mask(series)].astype("string").str.strip()
    if non_null.empty:
        return "empty"
    sample = non_null.head(200)
    numeric = pd.to_numeric(sample, errors="coerce")
    if numeric.notna().mean() > 0.95:
        return "integer" if (numeric.dropna() % 1 == 0).all() else "number"
    if sample.map(is_email).mean() > 0.8:
        return "email"
    if sample.map(is_url).mean() > 0.8:
        return "url"
    if sample.map(is_phone).mean() > 0.8:
        return "phone"
    if _maybe_datetime_ratio(sample) > 0.8:
        return "date"
    return "string"


def profile_column(series: pd.Series, name: str) -> ColumnProfile:
    total = len(series)
    nulls = int(null_mask(series).sum())
    non_null = series[~null_mask(series)]
    unique = int(non_null.nunique())
    semantic = _infer_semantic_type(series)

    cmin = cmax = cmean = None
    if semantic in ("integer", "number"):
        numeric = pd.to_numeric(non_null, errors="coerce")
        if numeric.notna().any():
            cmin, cmax = float(numeric.min()), float(numeric.max())
            cmean = round(float(numeric.mean()), 4)

    top = [(str(k), int(v)) for k, v in non_null.astype("string").value_counts().head(5).items()]
    return ColumnProfile(
        name=name,
        dtype=str(series.dtype),
        inferred_type=semantic,
        count=total,
        null_count=nulls,
        null_pct=round(nulls / total, 4) if total else 0.0,
        unique_count=unique,
        unique_pct=round(unique / total, 4) if total else 0.0,
        min=cmin,
        max=cmax,
        mean=cmean,
        top_values=top,
    )


def profile_dataset(df: pd.DataFrame, name: str, source_type: str) -> DatasetProfile:
    return DatasetProfile(
        name=name,
        source_type=source_type,
        row_count=int(len(df)),
        column_count=int(df.shape[1]),
        columns=[profile_column(df[c], str(c)) for c in df.columns],
    )
