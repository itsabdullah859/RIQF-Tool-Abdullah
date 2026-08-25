"""About page: formula, methodology, data sources, and stated assumptions."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from riqf.config import load_risk_thresholds, load_weights  # noqa: E402
from riqf.data_loader import load_sources  # noqa: E402
from riqf.theme import inject_css, md_safe, section_header_html  # noqa: E402


def main() -> None:
    inject_css()

    st.markdown(
        '<div class="riqf-hero" style="padding:2rem 2.5rem;">'
        '<div class="riqf-hero-eyebrow">Methodology &amp; provenance</div>'
        '<h1 style="font-size:1.85rem !important;">\u2139\ufe0f About This Tool</h1>'
        "<p>This tool is the practical artefact (40% of the module grade) for an MSc Applied "
        "Research Project at Dublin Business School, researching the <b>JBS Foods (2021)</b> "
        "ransomware attack and proposing RIQF as a quantitative, budget-justifying alternative "
        'to qualitative "risk score" approaches.</p></div>',
        unsafe_allow_html=True,
    )

    st.markdown(section_header_html("\U0001f9ee", "The Formula"), unsafe_allow_html=True)
    with st.container(border=True):
        st.latex(r"ImpactScore = (TTR \times \alpha) + (L \times \beta) + RC")
        st.markdown(
            """
- **TTR** (Time to Recover) \u2014 hours of operational shutdown.
- **\u03b1 (alpha)** \u2014 Production Loss Ratio, USD lost per hour of downtime. Industry-specific,
  configured in `config/weights.yaml`.
- **L** \u2014 Leakage Factor, derived from records leaked and data sensitivity level.
- **\u03b2 (beta)** \u2014 Exfiltration Weight, USD penalty per leaked record.
- **RC** \u2014 Recovery Cost: ransom + IT recovery + legal expenses.

**ImpactScore is USD-denominated** \u2014 a dollar-scale forecast of an incident's
financial impact, matching the dissertation's framing of RIQF as a tool to "justify
cybersecurity budgets based on potential downtime costs." Risk category
(Low/Medium/High/Critical) is a *derived banding* on top of this dollar figure, not
a separate 0-100 index.
"""
        )

    weights = load_weights()
    risk_config = load_risk_thresholds()

    st.markdown(section_header_html("\U0001f4cc", "Stated Assumptions"), unsafe_allow_html=True)
    st.caption("Read before citing this tool's output \u2014 every academically load-bearing number is sourced here.")

    with st.expander("1. Alpha and beta values are derived, not directly observed", expanded=True):
        st.write(md_safe(weights.global_default_derivation_note))
        for industry, entry in weights.alpha_by_industry.items():
            st.markdown(f"**{industry}**: {md_safe(entry.derivation_note)}")
        st.markdown(f"**Beta (all industries)**: {md_safe(weights.beta_derivation_note)}")

    with st.expander("2. Leakage scaling method"):
        st.write(md_safe(weights.leakage_justification_note))

    with st.expander("3. Risk classification thresholds are a self-defined scale"):
        st.write(md_safe(risk_config.normalized_derivation_note))
        st.write(md_safe(risk_config.quartile_derivation_note))

    with st.expander("4. Small sample size (n=7)"):
        st.write(
            "H1/H2 statistical analysis on the Graphs page is descriptive/"
            "illustrative given the small number of named case studies, not an "
            "inferentially robust regression. This limitation is stated "
            "explicitly to pre-empt the 'Methodological Validation' feedback "
            "already noted for this project."
        )

    with st.expander("5. NIST CSF maturity tiers are researcher-estimated"):
        st.write(
            "None of the organizations in this dataset published an official NIST "
            "CSF self-assessment. Maturity tiers (1-4) in the dataset are this "
            "research team's own estimate from qualitative reporting (patch "
            "hygiene, MFA presence, segmentation, incident response maturity "
            "described in press coverage) \u2014 treat as illustrative."
        )

    st.markdown(section_header_html("\U0001f4da", "Data Sources"), unsafe_allow_html=True)
    with st.container(border=True):
        sources_df = load_sources()
        with st.container(height=400):
            st.table(
                sources_df[["citation_key", "full_harvard_reference", "publisher_type", "accessed_date"]]
                .reset_index(drop=True)
            )
        st.caption(
            "Full per-field citations and per-incident notes are in "
            "data/processed/incidents.csv and data/data_dictionary.md."
        )


main()
