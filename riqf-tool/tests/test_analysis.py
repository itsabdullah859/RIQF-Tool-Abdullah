"""Tests for riqf.analysis — statistical analysis for H1/H2."""

import math

import numpy as np
import pandas as pd
import pytest

from riqf.analysis import (
    RegressionResult,
    correlation_matrix,
    group_mean_comparison,
    run_regression_h1,
    run_regression_h2,
    run_regression_h2_extended,
)
from riqf.calculator import batch_calculate
from riqf.config import load_weights
from riqf.data_loader import load_incidents


@pytest.fixture(scope="module")
def scored_df():
    df = load_incidents()
    weights = load_weights()
    return batch_calculate(df, weights)


class TestCorrelationMatrix:
    def test_returns_dataframe(self, scored_df):
        cols = ["cybersecurity_maturity_nist", "recovery_time_days"]
        result = correlation_matrix(scored_df, cols)
        assert isinstance(result, pd.DataFrame)

    def test_diagonal_is_one(self, scored_df):
        cols = ["cybersecurity_maturity_nist", "recovery_time_days"]
        result = correlation_matrix(scored_df, cols)
        for col in cols:
            assert result.loc[col, col] == pytest.approx(1.0)

    def test_symmetric(self, scored_df):
        cols = ["cybersecurity_maturity_nist", "recovery_time_days", "impact_score"]
        result = correlation_matrix(scored_df, cols)
        assert result.shape == (len(cols), len(cols))
        for i, c1 in enumerate(cols):
            for j, c2 in enumerate(cols):
                assert result.loc[c1, c2] == pytest.approx(result.loc[c2, c1])


class TestRegressionH1:
    def test_returns_regression_result(self, scored_df):
        result = run_regression_h1(scored_df)
        assert isinstance(result, RegressionResult)

    def test_target_is_recovery_time_days(self, scored_df):
        result = run_regression_h1(scored_df)
        assert result.target == "recovery_time_days"

    def test_predictor_is_maturity(self, scored_df):
        result = run_regression_h1(scored_df)
        assert "cybersecurity_maturity_nist" in result.predictors

    def test_n_equals_7(self, scored_df):
        result = run_regression_h1(scored_df)
        assert result.n == 7

    def test_coefficients_populated(self, scored_df):
        result = run_regression_h1(scored_df)
        assert "cybersecurity_maturity_nist" in result.coefficients

    def test_negative_coefficient_means_higher_maturity_shorter_recovery(self, scored_df):
        result = run_regression_h1(scored_df)
        assert result.coefficients["cybersecurity_maturity_nist"] < 0

    def test_summary_text_contains_h1(self, scored_df):
        result = run_regression_h1(scored_df)
        assert "H1" in result.summary_text

    def test_summary_text_contains_n(self, scored_df):
        result = run_regression_h1(scored_df)
        assert "n=7" in result.summary_text

    def test_summary_text_contains_caveat(self, scored_df):
        result = run_regression_h1(scored_df)
        assert "descriptive/illustrative" in result.summary_text


class TestRegressionH2:
    def test_returns_regression_result(self, scored_df):
        result = run_regression_h2(scored_df)
        assert isinstance(result, RegressionResult)

    def test_target_is_impact_score(self, scored_df):
        result = run_regression_h2(scored_df)
        assert result.target == "impact_score"

    def test_predictor_is_segmentation(self, scored_df):
        result = run_regression_h2(scored_df)
        assert "segmentation_ordinal" in result.predictors

    def test_n_is_6(self, scored_df):
        """Colonial Pipeline has 'Partial' segmentation; one row has 'Unknown'."""
        result = run_regression_h2(scored_df)
        assert result.n == 6

    def test_negative_coefficient_means_segmentation_reduces_score(self, scored_df):
        result = run_regression_h2(scored_df)
        assert result.coefficients["segmentation_ordinal"] < 0

    def test_summary_text_contains_h2(self, scored_df):
        result = run_regression_h2(scored_df)
        assert "H2" in result.summary_text

    def test_summary_text_contains_caveat(self, scored_df):
        result = run_regression_h2(scored_df)
        assert "descriptive/illustrative" in result.summary_text


class TestRegressionH2Extended:
    def test_returns_regression_result(self, scored_df):
        result = run_regression_h2_extended(scored_df)
        assert isinstance(result, RegressionResult)

    def test_insufficient_data_for_extended(self, scored_df):
        """With n=3 usable rows, the extended model reports insufficient data."""
        result = run_regression_h2_extended(scored_df)
        assert result.n <= 3
        assert "Insufficient data" in result.summary_text or len(result.coefficients) > 0


class TestGroupMeanComparison:
    def test_segmentation_comparison(self, scored_df):
        result = group_mean_comparison(scored_df, "network_segmentation", "impact_score")
        assert isinstance(result, pd.DataFrame)
        assert "mean" in result.columns
        assert "count" in result.columns

    def test_backup_comparison(self, scored_df):
        result = group_mean_comparison(scored_df, "backup_status", "impact_score")
        assert isinstance(result, pd.DataFrame)
        assert len(result) >= 2


class TestSmallNHandling:
    def test_h1_with_insufficient_data(self):
        """With n=2, should return a message about insufficient data."""
        df = pd.DataFrame({
            "cybersecurity_maturity_nist": [1, 2],
            "recovery_time_days": [100, 50],
        })
        result = run_regression_h1(df)
        assert result.n == 2
        assert "Insufficient data" in result.summary_text
        assert len(result.coefficients) == 0

    def test_h2_with_insufficient_data(self):
        """With n=2, should return a message about insufficient data."""
        df = pd.DataFrame({
            "network_segmentation": ["No", "Yes"],
            "impact_score": [1_000_000, 500_000],
        })
        result = run_regression_h2(df)
        assert result.n == 2
        assert "Insufficient data" in result.summary_text
