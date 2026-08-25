"""Results page: shows the last-run assessment's ImpactScore, risk category,
breakdown chart, and a downloadable summary report."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from riqf.charts import impact_score_breakdown_chart  # noqa: E402
from riqf.report import (  # noqa: E402
    PDF_AVAILABLE,
    generate_pdf_report,
    generate_summary_report,
    report_to_bytes,
)
from riqf.theme import inject_css, md_safe, risk_badge_html, section_header_html  # noqa: E402


def main() -> None:
    inject_css()

    result = st.session_state.get("last_result")
    classification = st.session_state.get("last_classification")
    incident = st.session_state.get("last_incident")

    if result is None or classification is None or incident is None:
        st.markdown(
            '<div class="riqf-callout">No assessment has been run yet. Head to the '
            "Assessment page to score a case study or a custom incident.</div>",
            unsafe_allow_html=True,
        )
        st.write("")
        st.page_link("pages/1_Assessment.py", label="Go to Assessment", icon="\U0001f4dd")
        return

    st.markdown(
        f'<div class="riqf-hero" style="padding:2rem 2.5rem;">'
        f'<div class="riqf-hero-eyebrow">Assessment result</div>'
        f'<h1 style="font-size:1.85rem !important;">{result.organization}</h1>'
        f"</div>",
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1.3, 1, 1])
    col1.metric("ImpactScore", f"${result.impact_score:,.0f}")
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(risk_badge_html(classification.label), unsafe_allow_html=True)
    if classification.method == "normalized" and classification.normalized_value is not None:
        col3.metric("Normalized Score", f"{classification.normalized_value:.1f} / 100")
    elif classification.method == "quartile" and classification.percentile is not None:
        col3.metric("Percentile vs. Dataset", f"{classification.percentile:.0f}th")

    st.markdown(section_header_html("\U0001f9e9", "Component Breakdown"), unsafe_allow_html=True)
    with st.container(border=True):
        fig = impact_score_breakdown_chart(
            result.ttr_component, result.leakage_component, result.recovery_cost
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

        bc1, bc2, bc3 = st.columns(3)
        bc1.metric("TTR \u00d7 \u03b1 (downtime cost)", f"${result.ttr_component:,.0f}", f"{result.ttr_pct}% of total", delta_color="off")
        bc2.metric("L \u00d7 \u03b2 (leakage cost)", f"${result.leakage_component:,.0f}", f"{result.leakage_pct}% of total", delta_color="off")
        bc3.metric("Recovery Cost", f"${result.recovery_cost:,.0f}", f"{result.recovery_cost_pct}% of total", delta_color="off")

    st.markdown(section_header_html("\U0001f4c4", "Summary Report"), unsafe_allow_html=True)
    with st.container(border=True):
        report_md = generate_summary_report(result, classification, incident)
        st.markdown(md_safe(report_md))

        dl_col1, dl_col2 = st.columns(2)
        dl_col1.download_button(
            "\u2b07\ufe0f Download report (Markdown)",
            data=report_to_bytes(report_md),
            file_name=f"riqf_report_{result.organization.replace(' ', '_')}.md",
            mime="text/markdown",
        )
        if PDF_AVAILABLE:
            dl_col2.download_button(
                "\u2b07\ufe0f Download report (PDF)",
                data=generate_pdf_report(result, classification, incident),
                file_name=f"riqf_report_{result.organization.replace(' ', '_')}.pdf",
                mime="application/pdf",
            )
        else:
            dl_col2.caption("PDF export unavailable: `fpdf2` is not installed in this environment.")

    st.page_link("pages/3_Graphs.py", label="See how this compares to other case studies", icon="\U0001f4c8")


main()
