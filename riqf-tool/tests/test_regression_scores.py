"""Regression tests pinning the published research results.

These guard the numbers quoted in the dissertation/presentation against silent
drift in the dataset or configuration. Every value asserted here is *computed
live* from data/processed/incidents.csv + config/weights.yaml via the same
pipeline the dashboard and scripts/run_stats_analysis.py use — nothing is
hardcoded into application code; these tests only pin what the pipeline
currently produces so any change that moves a published figure must be a
conscious, explainable decision (update dataset/config AND these expectations).

Published reference values (dissertation Chapter 5 / presentation):

    ImpactScores:
        Change Healthcare   ~ $2.965bn
        HSE Ireland         ~ $1.192bn
        JBS Foods           ~ $545.24M   (alpha $7.42M/h from revenue/8760)
        Norsk Hydro         ~ $251.4M    (global fallback alpha)
        CDK Global          ~ $159.4M    (global fallback alpha)
        MGM Resorts         ~ $94M       (alpha $350k/h directly reported)
        Colonial Pipeline   ~ $25.77M    (alpha $148,400/h revenue-derived)

    Quartile thresholds: Q1 ~ $126.7M, Median ~ $251.4M, Q3 ~ $868.6M
        Critical: Change Healthcare, HSE Ireland
        High:     JBS Foods, Norsk Hydro
        Medium:   CDK Global
        Low:      MGM Resorts, Colonial Pipeline

    H1: beta1 ~ -52.4 days per maturity tier, R^2 ~ 0.38, n=7
    H2: beta1 ~ -$477.1M per segmentation step, R^2 ~ 0.32, n=6

Also guards the historical alpha double-counting bug (see config/weights.yaml):
an incident's own total financial loss divided by its own downtime must never
be reintroduced as that incident's industry alpha.
"""

from __future__ import annotations

import pytest

from riqf.analysis import run_regression_h1, run_regression_h2
from riqf.calculator import batch_calculate
from riqf.classifier import classify_quartile, compute_quartile_thresholds
from riqf.config import load_weights
from riqf.data_loader import load_incidents


@pytest.fixture(scope="module")
def scored_df():
    df = load_incidents()
    weights = load_weights()
    return batch_calculate(df, weights)


@pytest.fixture(scope="module")
def scores_by_org(scored_df):
    return dict(zip(scored_df["organization"], scored_df["impact_score"]))


# ---------------------------------------------------------------------------
# The seven published ImpactScores
# ---------------------------------------------------------------------------

PUBLISHED_SCORES_USD = {
    "Change Healthcare": 2_965_135_214.63,
    "HSE Ireland": 1_192_000_000.00,
    "JBS Foods": 545_240_000.00,
    "Norsk Hydro": 251_400_000.00,
    "CDK Global": 159_400_000.00,
    "MGM Resorts": 94_000_000.00,
    "Colonial Pipeline": 25_769_600.00,
}


class TestPublishedImpactScores:
    @pytest.mark.parametrize("organization", sorted(PUBLISHED_SCORES_USD))
    def test_published_score_matches_pipeline(self, scores_by_org, organization):
        expected = PUBLISHED_SCORES_USD[organization]
        assert scores_by_org[organization] == pytest.approx(expected, rel=1e-6), (
            f"{organization}'s ImpactScore drifted from the published research value. "
            "If this change is intentional (dataset/config edit), update the dataset "
            "docs, dissertation Chapter 5, and PUBLISHED_SCORES_USD together."
        )

    def test_all_seven_case_studies_scored(self, scores_by_org):
        assert set(scores_by_org) == set(PUBLISHED_SCORES_USD)

    def test_components_sum_to_impact_for_every_row(self, scored_df):
        total = (
            scored_df["ttr_component"]
            + scored_df["leakage_component"]
            + scored_df["recovery_cost_component"]
        )
        assert (total - scored_df["impact_score"]).abs().max() < 0.01


# ---------------------------------------------------------------------------
# Quartile thresholds + classifications (presentation Section: quartile results)
# ---------------------------------------------------------------------------

class TestQuartileResults:
    def test_quartile_thresholds_match_published(self, scored_df):
        th = compute_quartile_thresholds(scored_df["impact_score"])
        assert th["q1"] == pytest.approx(126_700_000, rel=1e-3)
        assert th["median"] == pytest.approx(251_400_000, rel=1e-3)
        assert th["q3"] == pytest.approx(868_620_000, rel=1e-3)

    def test_published_quartile_classifications(self, scored_df):
        expected_labels = {
            "Change Healthcare": "Critical",
            "HSE Ireland": "Critical",
            "JBS Foods": "High",
            "Norsk Hydro": "High",
            "CDK Global": "Medium",
            "MGM Resorts": "Low",
            "Colonial Pipeline": "Low",
        }
        for _, row in scored_df.iterrows():
            result = classify_quartile(row["impact_score"], scored_df["impact_score"])
            org = row["organization"]
            assert result.label == expected_labels[org], (
                f"{org} classified as {result.label}, published as {expected_labels[org]}"
            )


# ---------------------------------------------------------------------------
# H1/H2 published coefficients (same pipeline as dashboard + CLI)
# ---------------------------------------------------------------------------

class TestPublishedRegressionCoefficients:
    def test_h1_coefficient_and_r2(self, scored_df):
        h1 = run_regression_h1(scored_df)
        assert h1.n == 7
        coef = h1.coefficients["cybersecurity_maturity_nist"]
        # Published: beta1 ~ -52.4 days per maturity tier, R^2 ~ 0.38.
        assert coef == pytest.approx(-52.4167, abs=0.01)
        assert h1.r_squared == pytest.approx(0.3782, abs=0.005)

    def test_h2_coefficient_and_r2(self, scored_df):
        h2 = run_regression_h2(scored_df)
        assert h2.n == 6  # one case study has 'Unknown' segmentation
        coef = h2.coefficients["segmentation_ordinal"]
        # Published: beta1 ~ -$477.1M per segmentation step, R^2 ~ 0.32.
        assert coef == pytest.approx(-477_125_200, rel=1e-6)
        assert h2.r_squared == pytest.approx(0.3165, abs=0.005)


# ---------------------------------------------------------------------------
# Anti-double-counting guard (config/weights.yaml "REMOVED_double_counting")
# ---------------------------------------------------------------------------

class TestNoAlphaDoubleCounting:
    """The historical bug: an industry's alpha was derived by dividing an
    incident's own reported total cost by its own downtime, then adding RC on
    top — silently doubling the ImpactScore. If anyone re-adds such a value to
    weights.yaml, this test fails."""

    def test_no_industry_alpha_equals_any_own_incident_implied_rate(self, scored_df):
        weights = load_weights()
        implied_rates = {}
        for _, row in scored_df.iterrows():
            fin_loss = row.get("financial_loss_total_usd")
            downtime = row.get("downtime_hours")
            if fin_loss and downtime:
                implied_rates[row["organization"]] = float(fin_loss) / float(downtime)

        for industry, entry in weights.alpha_by_industry.items():
            if entry.value_usd_per_hour is None:
                continue
            for org, implied in implied_rates.items():
                same_incident = scored_df.loc[
                    scored_df["organization"] == org, "industry"
                ].iloc[0] == industry
                if same_incident:
                    assert entry.value_usd_per_hour != pytest.approx(implied, rel=0.05), (
                        f"{industry} alpha ({entry.value_usd_per_hour}) equals {org}'s own "
                        f"financial_loss_total_usd / downtime_hours ({implied:,.2f}) - the exact "
                        "double-counting derivation documented as removed in config/weights.yaml."
                    )

    def test_removed_double_counting_industries_still_fall_back(self):
        weights = load_weights()
        for industry in ("Manufacturing", "Healthcare", "Automotive-IT Services"):
            entry = weights.alpha_by_industry[industry]
            assert entry.value_usd_per_hour is None, (
                f"{industry} has a non-null alpha again; confirm it is NOT derived from "
                "its own case study's already-counted total cost before accepting it."
            )

    def test_norsk_hydro_not_silently_doubled(self, scores_by_org):
        """Historical bug symptom: Hydro scored ~$150M ($75M TTR reproducing its
        own $75M reported cost, + $75M RC added again). Correct score uses the
        global fallback alpha and lands at ~$251.4M — pinned above; also assert
        it is nowhere near either doubled value."""
        hydro = scores_by_org["Norsk Hydro"]
        assert hydro == pytest.approx(251_400_000, rel=1e-6)
        assert hydro != pytest.approx(150_000_000, rel=0.10)
