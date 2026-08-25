"""Graphs page: dataset-wide comparisons and H1/H2 statistical analysis."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from riqf.analysis import (  # noqa: E402
    correlation_matrix,
    group_mean_comparison,
    run_regression_h1,
    run_regression_h2,
    run_regression_h2_extended,
)
from riqf.calculator import batch_calculate  # noqa: E402
from riqf.charts import (  # noqa: E402
    downtime_comparison_chart,
    financial_loss_chart,
    impact_score_ranking_chart,
    impact_score_trend_chart,
    industry_comparison_chart,
    maturity_comparison_chart,
    recovery_cost_comparison_chart,
    risk_category_distribution_chart,
    segmentation_comparison_chart,
)
from riqf.classifier import classify_quartile  # noqa: E402
from riqf.config import load_weights  # noqa: E402
from riqf.data_loader import load_incidents  # noqa: E402
from riqf.theme import inject_css, md_safe, section_header_html  # noqa: E402

PLOT_CONFIG = {"displayModeBar": False}


@st.cache_data
def get_scored_dataset():
    df = load_incidents()
    weights = load_weights()
    scored = batch_calculate(df, weights)
    scored["risk_category"] = scored["impact_score"].apply(
        lambda s: classify_quartile(s, scored["impact_score"]).label
    )
    return scored


def main() -> None:
    inject_css()

    scored = get_scored_dataset()

    st.markdown(
        f'<div class="riqf-hero" style="padding:2rem 2.5rem;">'
        f'<div class="riqf-hero-eyebrow">Case-study dataset</div>'
        f'<h1 style="font-size:1.85rem !important;">\U0001f4c8 Graphs &amp; Comparisons</h1>'
        f"<p>n={len(scored)} \u2014 risk categories below use the quartile method, computed live "
        "from this dataset's own ImpactScore distribution.</p></div>",
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9 = st.tabs(
            [
                "\U0001f3ed Industry", "\u23f1\ufe0f Downtime", "\U0001f4b0 Financial Loss",
                "\U0001f6e0\ufe0f Recovery Cost", "\U0001f9ed Maturity",
                "\U0001f512 Segmentation", "\U0001f3af Risk Distribution",
                "\U0001f4ca Ranking", "\U0001f4c9 Trend",
            ]
        )
        with tab1:
            st.plotly_chart(industry_comparison_chart(scored), width="stretch", config=PLOT_CONFIG)
        with tab2:
            st.plotly_chart(downtime_comparison_chart(scored), width="stretch", config=PLOT_CONFIG)
        with tab3:
            st.plotly_chart(financial_loss_chart(scored), width="stretch", config=PLOT_CONFIG)
        with tab4:
            st.plotly_chart(recovery_cost_comparison_chart(scored), width="stretch", config=PLOT_CONFIG)
        with tab5:
            st.plotly_chart(maturity_comparison_chart(scored), width="stretch", config=PLOT_CONFIG)
        with tab6:
            st.plotly_chart(segmentation_comparison_chart(scored), width="stretch", config=PLOT_CONFIG)
        with tab7:
            st.plotly_chart(risk_category_distribution_chart(scored), width="stretch", config=PLOT_CONFIG)
        with tab8:
            st.plotly_chart(impact_score_ranking_chart(scored), width="stretch", config=PLOT_CONFIG)
        with tab9:
            st.plotly_chart(impact_score_trend_chart(scored), width="stretch", config=PLOT_CONFIG)

    st.markdown(section_header_html("\U0001f5c2\ufe0f", "Underlying Data"), unsafe_allow_html=True)
    display_cols = [
        "organization", "industry", "year", "downtime_hours", "recovery_cost_usd",
        "impact_score", "risk_category", "cybersecurity_maturity_nist",
        "network_segmentation", "data_confidence",
    ]
    display_df = scored[display_cols].reset_index(drop=True).copy()
    display_df["impact_score"] = display_df["impact_score"].round(0).astype("int64")
    st.table(display_df)

    st.markdown(section_header_html("\U0001f52c", "H1 / H2 Statistical Analysis"), unsafe_allow_html=True)
    st.markdown(
        f'<div class="riqf-callout">\u26a0\ufe0f n={len(scored)}. Treat the results below as '
        "descriptive/illustrative, not statistically confirmatory \u2014 no train/test split "
        "is meaningful at this sample size.</div>",
        unsafe_allow_html=True,
    )
    st.write("")

    h1 = run_regression_h1(scored)
    h2 = run_regression_h2(scored)
    h2_ext = run_regression_h2_extended(scored)

    hcol1, hcol2 = st.columns(2)
    with hcol1, st.container(border=True):
        st.markdown("**H1** \u2014 Cybersecurity Maturity vs. Recovery Duration")
        st.write(md_safe(h1.summary_text))
    with hcol2, st.container(border=True):
        st.markdown("**H2** \u2014 Network Segmentation as a Predictor of Reduced ImpactScore")
        st.write(md_safe(h2.summary_text))
        st.caption(md_safe(h2_ext.summary_text))

    with st.expander("Correlation Matrix"):
        cols = ["cybersecurity_maturity_nist", "downtime_hours", "recovery_time_days", "recovery_cost_usd", "impact_score"]
        st.table(correlation_matrix(scored, cols).round(2))

    with st.expander("Group-Mean Comparisons (Robustness Supplement)"):
        st.write("Mean ImpactScore by network segmentation status:")
        segmentation_means = group_mean_comparison(scored, "network_segmentation", "impact_score")
        segmentation_means["mean"] = segmentation_means["mean"].round(0).astype("int64")
        st.table(segmentation_means.set_index("network_segmentation"))
        st.write("Mean ImpactScore by backup status:")
        backup_means = group_mean_comparison(scored, "backup_status", "impact_score")
        backup_means["mean"] = backup_means["mean"].round(0).astype("int64")
        st.table(backup_means.set_index("backup_status"))


main()
