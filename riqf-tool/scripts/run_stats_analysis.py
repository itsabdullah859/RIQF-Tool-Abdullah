"""CLI: run H1/H2 correlation & regression analysis and print dissertation-ready output.

Usage:
    python scripts/run_stats_analysis.py

Paste the printed tables/summaries directly into dissertation Chapter 5 (Results).
Also surfaced interactively in pages/3_Graphs.py.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from riqf.analysis import (  # noqa: E402
    correlation_matrix,
    group_mean_comparison,
    run_regression_h1,
    run_regression_h2,
    run_regression_h2_extended,
)
from riqf.calculator import batch_calculate  # noqa: E402
from riqf.config import load_weights  # noqa: E402
from riqf.data_loader import load_incidents  # noqa: E402


def main() -> int:
    df = load_incidents()
    weights = load_weights()
    scored = batch_calculate(df, weights)

    print("=" * 70)
    print("RIQF Statistical Analysis — H1 / H2")
    print(f"n = {len(scored)} case studies")
    print("=" * 70)

    print("\n--- Correlation matrix ---")
    corr_cols = [
        "cybersecurity_maturity_nist",
        "downtime_hours",
        "recovery_time_days",
        "recovery_cost_usd",
        "impact_score",
    ]
    print(correlation_matrix(scored, corr_cols).round(2).to_string())

    print("\n--- H1: cybersecurity maturity vs. recovery time ---")
    h1 = run_regression_h1(scored)
    print(h1.summary_text)
    print(f"Coefficients: {h1.coefficients}")

    print("\n--- H2: network segmentation vs. ImpactScore ---")
    h2 = run_regression_h2(scored)
    print(h2.summary_text)
    print(f"Coefficients: {h2.coefficients}")

    h2_ext = run_regression_h2_extended(scored)
    print("\n--- H2 (extended, supplementary): + maturity + backup status ---")
    print(h2_ext.summary_text)
    print(f"Standardized coefficients: {h2_ext.coefficients}")

    print("\n--- Robustness supplement: mean ImpactScore by segmentation status ---")
    print(group_mean_comparison(scored, "network_segmentation", "impact_score").to_string(index=False))

    print("\n--- Robustness supplement: mean ImpactScore by backup status ---")
    print(group_mean_comparison(scored, "backup_status", "impact_score").to_string(index=False))

    print(
        "\nNOTE: with n={} case studies, treat all results above as descriptive/"
        "illustrative, not statistically confirmatory. State this explicitly in "
        "Discussion/Limitations.".format(len(scored))
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
