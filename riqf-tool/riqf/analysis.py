"""Statistical analysis for H1/H2, using scikit-learn.

H1: pre-incident cybersecurity maturity (NIST CSF tier) vs. recovery duration.
H2: network segmentation as a predictor of reduced RIQF ImpactScore.

IMPORTANT LIMITATION (state this in the dissertation, and it is also surfaced in the
dashboard and docs/testing_report.md): with only 7 named case studies, this is
descriptive/illustrative analysis, not an inferentially robust regression. No
train/test split is meaningful at this sample size. Results should be framed as
"directionally consistent with H1/H2" rather than statistically confirmed.

No Streamlit dependency - importable from pages/3_Graphs.py (interactive) and
scripts/run_stats_analysis.py (CLI, for pasting output into dissertation Chapter 5).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler

SMALL_N_CAVEAT = (
    "Caveat: n={n}. With this few case studies, results are descriptive/illustrative "
    "only, not inferentially robust. No train/test split is meaningful at this sample "
    "size (Requirements.docx Step 3 'Methodological Validation' feedback applies here)."
)

SEGMENTATION_ORDINAL = {"No": 0, "Partial": 1, "Yes": 2}
BACKUP_ORDINAL = {"No": 0, "Partial": 1, "Full": 2}


@dataclass
class RegressionResult:
    target: str
    predictors: list[str]
    n: int
    coefficients: dict[str, float]
    r_squared: float
    summary_text: str


def correlation_matrix(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Pearson correlation matrix across the given numeric columns (Step 11)."""
    return df[columns].corr(numeric_only=True)


def _encode_ordinal(series: pd.Series, mapping: dict[str, int]) -> pd.Series:
    return series.map(mapping)


def run_regression_h1(df: pd.DataFrame) -> RegressionResult:
    """H1: higher NIST maturity -> shorter recovery_time_days.
    X = cybersecurity_maturity_nist, y = recovery_time_days."""
    data = df.dropna(subset=["cybersecurity_maturity_nist", "recovery_time_days"])
    n = len(data)

    if n < 3:
        return RegressionResult(
            target="recovery_time_days",
            predictors=["cybersecurity_maturity_nist"],
            n=n,
            coefficients={},
            r_squared=float("nan"),
            summary_text=f"Insufficient data (n={n}) to run H1 regression.",
        )

    X = data[["cybersecurity_maturity_nist"]].values
    y = data["recovery_time_days"].values

    model = LinearRegression().fit(X, y)
    r2 = model.score(X, y)
    coef = float(model.coef_[0])

    direction = "shorter" if coef < 0 else "longer"
    summary = (
        f"H1: each +1 NIST CSF maturity tier is associated with {abs(coef):.1f} "
        f"{direction} days of recovery time on average (R²={r2:.2f}, n={n}). "
        + SMALL_N_CAVEAT.format(n=n)
    )

    return RegressionResult(
        target="recovery_time_days",
        predictors=["cybersecurity_maturity_nist"],
        n=n,
        coefficients={"cybersecurity_maturity_nist": coef},
        r_squared=r2,
        summary_text=summary,
    )


def run_regression_h2(df: pd.DataFrame) -> RegressionResult:
    """H2 (primary test): network segmentation vs. ImpactScore, bivariate. Kept as
    a single predictor deliberately - several case studies have 'Unknown' backup
    status or maturity, and requiring all three predictors non-null (see
    run_regression_h2_extended) drops the usable sample to n=3, which is too thin
    to say anything. Segmentation alone is known for 6 of the 7 case studies, so
    this is the version that actually has enough data to report."""
    data = df.copy()
    data["segmentation_ordinal"] = _encode_ordinal(data["network_segmentation"], SEGMENTATION_ORDINAL)
    data = data.dropna(subset=["segmentation_ordinal", "impact_score"])
    n = len(data)

    if n < 3:
        return RegressionResult(
            target="impact_score",
            predictors=["segmentation_ordinal"],
            n=n,
            coefficients={},
            r_squared=float("nan"),
            summary_text=f"Insufficient data (n={n}) to run H2 regression.",
        )

    X = data[["segmentation_ordinal"]].values
    y = data["impact_score"].values

    model = LinearRegression().fit(X, y)
    r2 = model.score(X, y)
    coef = float(model.coef_[0])

    direction = "lower" if coef < 0 else "higher"
    summary = (
        f"H2 (primary, segmentation only): each +1 step of network segmentation "
        f"(No -> Partial -> Yes) is associated with a {direction} ImpactScore of "
        f"${abs(coef):,.0f} on average (R²={r2:.2f}, n={n}). "
        + SMALL_N_CAVEAT.format(n=n)
    )

    return RegressionResult(
        target="impact_score",
        predictors=["segmentation_ordinal"],
        n=n,
        coefficients={"segmentation_ordinal": coef},
        r_squared=r2,
        summary_text=summary,
    )


def run_regression_h2_extended(df: pd.DataFrame) -> RegressionResult:
    """H2 (extended, supplementary): segmentation + maturity + backup status as
    covariates, standardized coefficients to compare which is the 'top predictor'.
    Requires all three predictors non-null, which is a much smaller usable sample
    than the primary segmentation-only test above (see its docstring) - report
    alongside, not instead of, run_regression_h2()."""
    data = df.copy()
    data["segmentation_ordinal"] = _encode_ordinal(data["network_segmentation"], SEGMENTATION_ORDINAL)
    data["backup_ordinal"] = _encode_ordinal(data["backup_status"], BACKUP_ORDINAL)

    predictors = ["segmentation_ordinal", "cybersecurity_maturity_nist", "backup_ordinal"]
    data = data.dropna(subset=predictors + ["impact_score"])
    n = len(data)

    if n < 4:
        return RegressionResult(
            target="impact_score",
            predictors=predictors,
            n=n,
            coefficients={},
            r_squared=float("nan"),
            summary_text=(
                f"Insufficient data (n={n}) to run the extended H2 covariate model "
                "— too many case studies have an 'Unknown' backup_status or "
                "network_segmentation for all three predictors to be non-null "
                "simultaneously. See the primary segmentation-only H2 test instead."
            ),
        )

    X = data[predictors].values
    y = data["impact_score"].values

    x_scaler = StandardScaler().fit(X)
    y_scaler = StandardScaler().fit(y.reshape(-1, 1))
    X_scaled = x_scaler.transform(X)
    y_scaled = y_scaler.transform(y.reshape(-1, 1)).ravel()

    model = LinearRegression().fit(X_scaled, y_scaled)
    r2 = model.score(X_scaled, y_scaled)
    coefficients = dict(zip(predictors, [float(c) for c in model.coef_]))

    top_predictor = min(coefficients, key=lambda k: coefficients[k])
    summary = (
        f"H2 (extended): among segmentation, maturity, and backup status "
        f"(standardized coefficients), '{top_predictor}' has the strongest "
        f"association with ImpactScore (R²={r2:.2f}, n={n}). "
        + SMALL_N_CAVEAT.format(n=n)
    )

    return RegressionResult(
        target="impact_score",
        predictors=predictors,
        n=n,
        coefficients=coefficients,
        r_squared=r2,
        summary_text=summary,
    )


def group_mean_comparison(df: pd.DataFrame, group_col: str, value_col: str) -> pd.DataFrame:
    """Simple group-mean comparison (e.g. segmented vs. non-segmented average
    ImpactScore) as a robustness supplement to OLS on a tiny sample."""
    return df.groupby(group_col)[value_col].agg(["mean", "count"]).reset_index()
