"""Risk Classification Module.

Maps a raw USD ImpactScore to a Low / Medium / High / Critical risk category using
one of two methods (see config/risk_thresholds.yaml for the academic rationale):

  quartile   - bands computed live from the ImpactScore distribution of the actual
               case-study dataset. Best for comparing a case study against its peers.
  normalized - log-scale + min-max normalize to 0-100 against a fixed reference
               range, then apply fixed bands. Best for an open-ended custom
               (what-if) incident that may fall outside the historical data's range.

Neither method's thresholds are asserted as objectively "correct" - both are
academic judgment calls the student must be able to defend (see config file notes).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

import pandas as pd

from riqf.config import RiskThresholdsConfig

RISK_ORDER = ["Low", "Medium", "High", "Critical"]


@dataclass
class ClassificationResult:
    label: str
    method: str
    raw_score: float
    normalized_value: Optional[float] = None  # 0-100, only set for "normalized" method
    percentile: Optional[float] = None  # only set for "quartile" method


def compute_quartile_thresholds(scores: pd.Series) -> dict[str, float]:
    """Compute Q1 / median / Q3 cut points from a series of ImpactScores. Recomputed
    live each call rather than cached/hardcoded, so it never goes stale relative to
    the dataset (see config/risk_thresholds.yaml)."""
    clean = scores.dropna()
    if clean.empty:
        raise ValueError("Cannot compute quartile thresholds from an empty score series.")
    return {
        "q1": float(clean.quantile(0.25)),
        "median": float(clean.quantile(0.50)),
        "q3": float(clean.quantile(0.75)),
    }


def classify_quartile(score: float, reference_scores: pd.Series) -> ClassificationResult:
    """Classify `score` against quartiles computed from `reference_scores` (typically
    the full incidents.csv ImpactScore column, including `score` itself if it's one
    of the case studies)."""
    thresholds = compute_quartile_thresholds(reference_scores)

    if score < thresholds["q1"]:
        label = "Low"
    elif score < thresholds["median"]:
        label = "Medium"
    elif score < thresholds["q3"]:
        label = "High"
    else:
        label = "Critical"

    clean = reference_scores.dropna()
    percentile = float((clean < score).mean() * 100) if len(clean) else None

    return ClassificationResult(label=label, method="quartile", raw_score=score, percentile=percentile)


def normalize_score(
    score: float,
    min_ref: float,
    max_ref: float,
    log_scale: bool = True,
) -> float:
    """Normalize a raw USD score to 0-100 against a fixed reference range. Values
    outside [min_ref, max_ref] are clipped, so a custom incident far outside the
    historical range still gets a valid (saturated) classification instead of
    erroring."""
    if max_ref <= min_ref:
        raise ValueError("normalize_score: max_ref must be greater than min_ref")

    if score <= 0:
        return 0.0

    if log_scale:
        lo = math.log10(max(min_ref, 1))
        hi = math.log10(max(max_ref, 1))
        val = math.log10(max(score, 1))
    else:
        lo, hi, val = min_ref, max_ref, score

    if hi <= lo:
        # Degenerate after log-transform (e.g. min_ref and max_ref both < 1) -
        # fall back to linear normalization against the original range.
        lo, hi, val = min_ref, max_ref, score

    normalized = (val - lo) / (hi - lo) * 100
    return round(min(max(normalized, 0.0), 100.0), 2)


def classify_normalized(score: float, config: RiskThresholdsConfig) -> ClassificationResult:
    """Classify `score` using the fixed normalized-band method from
    config/risk_thresholds.yaml."""
    normalized = normalize_score(
        score,
        config.normalized_range_min_usd,
        config.normalized_range_max_usd,
        log_scale=config.normalized_log_scale,
    )

    label = config.normalized_bands[-1].label
    for band in config.normalized_bands:
        if normalized <= band.max_score:
            label = band.label
            break

    return ClassificationResult(
        label=label, method="normalized", raw_score=score, normalized_value=normalized
    )


def classify(
    score: float,
    method: str,
    risk_config: RiskThresholdsConfig,
    reference_scores: Optional[pd.Series] = None,
) -> ClassificationResult:
    """Dispatcher: classify `score` using either method. `reference_scores` is
    required for method='quartile'."""
    if method == "normalized":
        return classify_normalized(score, risk_config)
    if method == "quartile":
        if reference_scores is None:
            raise ValueError("classify(method='quartile') requires reference_scores")
        return classify_quartile(score, reference_scores)
    raise ValueError(f"Unknown classification method: {method!r}")
