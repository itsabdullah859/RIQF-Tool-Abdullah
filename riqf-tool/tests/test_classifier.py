import pandas as pd
import pytest

from riqf.config import load_risk_thresholds
from riqf.classifier import (
    classify_normalized,
    classify_quartile,
    compute_quartile_thresholds,
    normalize_score,
    RISK_ORDER,
)


@pytest.fixture(scope="module")
def risk_config():
    return load_risk_thresholds()


def test_quartile_thresholds_basic():
    scores = pd.Series([10, 20, 30, 40, 50, 60, 70, 80])
    thresholds = compute_quartile_thresholds(scores)
    assert thresholds["q1"] < thresholds["median"] < thresholds["q3"]


def test_quartile_thresholds_empty_series_raises():
    with pytest.raises(ValueError):
        compute_quartile_thresholds(pd.Series([], dtype=float))


def test_quartile_classification_boundaries():
    scores = pd.Series([10, 20, 30, 40, 50, 60, 70, 80])
    thresholds = compute_quartile_thresholds(scores)

    below_q1 = classify_quartile(thresholds["q1"] - 1, scores)
    assert below_q1.label == "Low"

    at_q3 = classify_quartile(thresholds["q3"], scores)
    assert at_q3.label == "Critical"


def test_quartile_classification_is_monotonic_with_score():
    scores = pd.Series([10, 20, 30, 40, 50, 60, 70, 80])
    ordered_labels = [classify_quartile(s, scores).label for s in sorted(scores)]
    ordered_ranks = [RISK_ORDER.index(label) for label in ordered_labels]
    assert ordered_ranks == sorted(ordered_ranks)


def test_normalize_score_clips_to_0_100():
    low = normalize_score(0.01, min_ref=1_000_000, max_ref=5_000_000_000, log_scale=True)
    high = normalize_score(1e15, min_ref=1_000_000, max_ref=5_000_000_000, log_scale=True)
    assert low == 0.0
    assert high == 100.0


def test_normalize_score_monotonic():
    values = [1_000_000, 10_000_000, 100_000_000, 1_000_000_000, 5_000_000_000]
    normalized = [
        normalize_score(v, min_ref=1_000_000, max_ref=5_000_000_000, log_scale=True)
        for v in values
    ]
    assert normalized == sorted(normalized)


def test_normalize_score_invalid_range_raises():
    with pytest.raises(ValueError):
        normalize_score(100, min_ref=100, max_ref=50)


def test_classify_normalized_boundaries(risk_config):
    result_low = classify_normalized(risk_config.normalized_range_min_usd, risk_config)
    assert result_low.label == "Low"

    result_high = classify_normalized(risk_config.normalized_range_max_usd, risk_config)
    assert result_high.label == "Critical"


def test_classify_normalized_returns_normalized_value(risk_config):
    result = classify_normalized(500_000_000, risk_config)
    assert result.normalized_value is not None
    assert 0 <= result.normalized_value <= 100
    assert result.method == "normalized"
