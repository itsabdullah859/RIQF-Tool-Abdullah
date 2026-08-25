"""Home page content. Routed to by app.py via st.navigation."""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from riqf.data_loader import load_incidents, load_sources  # noqa: E402
from riqf.theme import inject_css, section_header_html  # noqa: E402


@st.cache_data
def get_incidents():
    return load_incidents()


@st.cache_data
def get_sources_count():
    return len(load_sources())


def main() -> None:
    inject_css()
    incidents = get_incidents()

    st.markdown(
        f"""
        <div class="riqf-hero">
            <div class="riqf-hero-eyebrow">MSc Applied Research Project · Dublin Business School</div>
            <h1>RIQF Assessment &amp; Visualization Tool</h1>
            <p>Ransomware Impact Quantification Framework — a quantitative, budget-justifying
            alternative to qualitative "risk score" approaches, built around the
            <b>JBS Foods (2021)</b> ransomware attack and {len(incidents)} comparator case studies.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Case Studies", len(incidents))
    m2.metric("Industries", incidents["industry"].nunique())
    m3.metric("Years", f"{incidents['year'].min()}\u2013{incidents['year'].max()}")
    m4.metric("Sources", get_sources_count())

    st.markdown(section_header_html("\U0001f9ee", "The RIQF Formula"), unsafe_allow_html=True)
    with st.container(border=True):
        st.latex(r"ImpactScore = (TTR \times \alpha) + (L \times \beta) + RC")
        fc1, fc2 = st.columns(2)
        with fc1:
            st.markdown(
                """
- **TTR** — Time to Recover: total hours of operational shutdown
- **\u03b1 (alpha)** — Production Loss Ratio: revenue lost per hour, industry-specific
- **L** — Leakage Factor: impact of exfiltrated sensitive data
                """
            )
        with fc2:
            st.markdown(
                """
- **\u03b2 (beta)** — Exfiltration Weight: financial penalty per record leaked
- **RC** — Recovery Cost: direct expenses (ransom, IT, legal)
                """
            )

    st.markdown(
        f'<div class="riqf-callout">\U0001f4ce This is a small-sample (n={len(incidents)}) comparative '
        "research tool for an MSc dissertation, not a certified enterprise risk-scoring "
        "product. See the <b>About</b> page for full methodology, data sources, and stated "
        "assumptions.</div>",
        unsafe_allow_html=True,
    )

    st.markdown(section_header_html("\U0001f680", "Get Started"), unsafe_allow_html=True)
    # Each card contains one plain-text heading plus a short list of clickable
    # links. Only inline children (<span>/<a>) are used inside the wrapping
    # <div>: Streamlit's markdown renderer splits markup where an <a> wraps
    # block-level tags (<h4>/<p>) into several separate boxes, which breaks
    # the single-card design. Each link's href targets the page URL
    # registered in app.py via st.Page(url_path=...).
    nav1, nav2, nav3 = st.columns(3)
    with nav1:
        st.markdown(
            '<div class="riqf-nav-card">'
            '<span class="riqf-nav-card-title">\U0001F4DD Assessment</span>'
            '<a class="riqf-nav-link" href="/assessment">Score Unknown</a>'
            '<a class="riqf-nav-link" href="/assessment">Case Study</a>'
            '</div>',
            unsafe_allow_html=True,
        )
    with nav2:
        st.markdown(
            '<div class="riqf-nav-card">'
            '<span class="riqf-nav-card-title">\U0001F4C8 Graph</span>'
            '<a class="riqf-nav-link" href="/graphs">Industry Downtime</a>'
            '<a class="riqf-nav-link" href="/graphs">Financial Loss</a>'
            '<a class="riqf-nav-link" href="/graphs">Risk Distribution</a>'
            '</div>',
            unsafe_allow_html=True,
        )
    with nav3:
        st.markdown(
            '<div class="riqf-nav-card">'
            '<span class="riqf-nav-card-title">\u2139\ufe0f Methodology</span>'
            '<a class="riqf-nav-link" href="/about">Assumption</a>'
            '<a class="riqf-nav-link" href="/about">Derivations</a>'
            '<a class="riqf-nav-link" href="/about">Full Score</a>'
            '</div>',
            unsafe_allow_html=True,
        )


main()
