"""RIQF Assessment & Visualization Tool - app router.

Owns the single st.set_page_config() call and the sidebar (branding header,
sectioned navigation, theme toggle, footer). Actual page content lives in
pages/*.py, wired in via st.navigation/st.Page for full control over titles,
icons, and section grouping (the classic pages/ auto-discovery only offers a
flat, unlabelled list - not enough for a properly designed sidebar).

Run with: streamlit run app.py
"""

import streamlit as st

from riqf.theme import inject_css, sidebar_footer_html, sidebar_header_html, theme_toggle

st.set_page_config(
    page_title="RIQF Assessment & Visualization Tool",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()

with st.sidebar:
    st.markdown(sidebar_header_html(), unsafe_allow_html=True)

pages = {
    "Overview": [
        st.Page("pages/0_Home.py", title="Home", icon="🏠", default=True, url_path="home"),
    ],
    "Assess": [
        st.Page("pages/1_Assessment.py", title="Assessment", icon="📝", url_path="assessment"),
        st.Page("pages/2_Results.py", title="Results", icon="📊", url_path="results"),
    ],
    "Explore": [
        st.Page("pages/3_Graphs.py", title="Graphs", icon="📈", url_path="graphs"),
    ],
    "Reference": [
        st.Page("pages/4_About.py", title="About", icon="ℹ️", url_path="about"),
    ],
}

current_page = st.navigation(pages)

with st.sidebar:
    theme_toggle()
    st.markdown(sidebar_footer_html(), unsafe_allow_html=True)

current_page.run()
