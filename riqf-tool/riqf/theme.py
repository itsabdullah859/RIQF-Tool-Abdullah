"""Design system: validated color palette + Plotly chart template + shared CSS.

Colors are not hand-picked. They come from a validated categorical/status/chrome
palette (8 fixed-order categorical hues, a fixed status scale, and a chart-chrome
set) run through a CVD-safety and contrast validator. Light AND dark steps are
both part of that validated palette (same hues, different lightness steps per
mode - not two unrelated palettes). See docs/architecture.md ("Visual design
system") for which chart uses which slot and why.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Color palette
# ---------------------------------------------------------------------------

CATEGORICAL_ORDER = ["blue", "green", "magenta", "yellow", "aqua", "orange", "violet", "red"]
CATEGORICAL_LIGHT = {
    "blue": "#2563eb",
    "green": "#059669",
    "magenta": "#d946a8",
    "yellow": "#d97706",
    "aqua": "#0891b2",
    "orange": "#ea580c",
    "violet": "#7c3aed",
    "red": "#dc2626",
}
CATEGORICAL_DARK = {
    "blue": "#60a5fa",
    "green": "#34d399",
    "magenta": "#f472b6",
    "yellow": "#fbbf24",
    "aqua": "#22d3ee",
    "orange": "#fb923c",
    "violet": "#a78bfa",
    "red": "#f87171",
}

STATUS_ORDER = ["Low", "Medium", "High", "Critical"]
STATUS = {
    "Low": "#10b981",
    "Medium": "#f59e0b",
    "High": "#f97316",
    "Critical": "#ef4444",
}

CHROME_LIGHT = {
    "chart_surface": "#ffffff",
    "page_plane": "#f8fafc",
    "text_primary": "#0f172a",
    "text_secondary": "#475569",
    "text_muted": "#94a3b8",
    "gridline": "#e2e8f0",
    "baseline": "#cbd5e1",
    "border": "rgba(15,23,42,0.06)",
    "success_text": "#059669",
    "card_bg": "rgba(255,255,255,0.80)",
    "card_border": "rgba(15,23,42,0.06)",
    "input_bg": "#ffffff",
    "input_border": "#e2e8f0",
    "input_focus": "#2563eb",
    "hover_bg": "rgba(37,99,235,0.04)",
}
CHROME_DARK = {
    "chart_surface": "#1e293b",
    "page_plane": "#0f172a",
    "text_primary": "#f1f5f9",
    "text_secondary": "#cbd5e1",
    "text_muted": "#64748b",
    "gridline": "#334155",
    "baseline": "#475569",
    "border": "rgba(241,245,249,0.06)",
    "success_text": "#34d399",
    "card_bg": "rgba(30,41,59,0.70)",
    "card_border": "rgba(241,245,249,0.06)",
    "input_bg": "#1e293b",
    "input_border": "#334155",
    "input_focus": "#60a5fa",
    "hover_bg": "rgba(96,165,250,0.06)",
}

LOW_CONTRAST_SLOTS = {"magenta", "yellow", "aqua"}

# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------

FONT_STACK = '"Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'
HEADING_FONT = '"DM Sans", "Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'

# ---------------------------------------------------------------------------
# Theme mode helpers
# ---------------------------------------------------------------------------

THEME_SESSION_KEY = "riqf_theme_mode"


def get_theme_mode() -> str:
    import streamlit as st
    return st.session_state.get(THEME_SESSION_KEY, "light")


def is_dark() -> bool:
    return get_theme_mode() == "dark"


def get_chrome() -> dict:
    return CHROME_DARK if is_dark() else CHROME_LIGHT


def get_categorical() -> dict:
    return CATEGORICAL_DARK if is_dark() else CATEGORICAL_LIGHT


def theme_toggle() -> None:
    import streamlit as st

    options = ["Light", "Dark"]
    current_mode = get_theme_mode()
    current_index = 1 if current_mode == "dark" else 0

    selected = st.segmented_control(
        "Theme",
        options,
        default=options[current_index],
        key="riqf_theme_toggle_widget",
        label_visibility="collapsed",
    )
    selected_text = selected or ""
    new_mode = "dark" if "dark" in selected_text.lower() else "light"
    if new_mode != current_mode:
        st.session_state[THEME_SESSION_KEY] = new_mode
        st.rerun()


# ---------------------------------------------------------------------------
# Plotly helpers
# ---------------------------------------------------------------------------

def plotly_layout(title: str | None = None, show_legend: bool = False) -> dict:
    chrome = get_chrome()
    return dict(
        title=dict(
            text=title or "",
            font=dict(family=HEADING_FONT, size=15, color=chrome["text_primary"], weight=600),
        ),
        font=dict(family=FONT_STACK, size=13, color=chrome["text_secondary"]),
        paper_bgcolor=chrome["chart_surface"],
        plot_bgcolor=chrome["chart_surface"],
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.03,
            xanchor="right",
            x=1,
            font=dict(size=12, color=chrome["text_secondary"]),
            bgcolor="rgba(0,0,0,0)",
        ),
        margin=dict(l=60, r=30, t=56 if title else 28, b=50),
        hoverlabel=dict(
            bgcolor=chrome["chart_surface"],
            bordercolor=chrome["border"],
            font=dict(family=FONT_STACK, size=12, color=chrome["text_primary"]),
        ),
        hovermode="closest",
    )


def axis_defaults() -> dict:
    chrome = get_chrome()
    return dict(
        gridcolor=chrome["gridline"],
        linecolor=chrome["baseline"],
        tickfont=dict(family=FONT_STACK, size=11, color=chrome["text_muted"]),
        zeroline=False,
    )


def apply_axis_defaults(fig, **overrides) -> None:
    defaults = axis_defaults()
    fig.update_xaxes(**defaults)
    fig.update_yaxes(**defaults)
    if overrides:
        fig.update_layout(**overrides)


# ---------------------------------------------------------------------------
# CSS generation
# ---------------------------------------------------------------------------

def _build_custom_css(chrome: dict, categorical: dict, dark: bool) -> str:
    accent = categorical["blue"]
    accent_hover = categorical["blue"]

    # Hero gradients
    if dark:
        hero_gradient = (
            "linear-gradient(135deg, #0a0f1a 0%, #111d35 30%, #1a2d4d 55%, "
            "#1e3a5f 80%, #2563eb 100%)"
        )
        hero_shimmer = (
            "linear-gradient(110deg, transparent 30%, rgba(96,165,250,0.05) 50%, transparent 70%)"
        )
    else:
        hero_gradient = (
            "linear-gradient(135deg, #0f172a 0%, #1e3a5f 30%, #2563eb 70%, "
            "#3b82f6 100%)"
        )
        hero_shimmer = (
            "linear-gradient(110deg, transparent 30%, rgba(255,255,255,0.07) 50%, transparent 70%)"
        )

    # Shadows — refined, layered
    shadow_xs = "0 1px 2px rgba(0,0,0,0.04)" if not dark else "0 1px 3px rgba(0,0,0,0.24)"
    shadow_sm = (
        "0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.03)"
        if not dark else
        "0 1px 3px rgba(0,0,0,0.30), 0 1px 2px rgba(0,0,0,0.20)"
    )
    shadow_md = (
        "0 4px 6px -1px rgba(0,0,0,0.05), 0 2px 4px -2px rgba(0,0,0,0.03)"
        if not dark else
        "0 4px 8px -1px rgba(0,0,0,0.40), 0 2px 4px -2px rgba(0,0,0,0.30)"
    )
    shadow_lg = (
        "0 10px 15px -3px rgba(0,0,0,0.06), 0 4px 6px -4px rgba(0,0,0,0.03)"
        if not dark else
        "0 10px 20px -3px rgba(0,0,0,0.50), 0 4px 8px -4px rgba(0,0,0,0.30)"
    )
    shadow_hero = (
        "0 20px 60px -15px rgba(0,0,0,0.30), 0 0 0 1px rgba(255,255,255,0.05)"
        if not dark else
        "0 20px 60px -15px rgba(0,0,0,0.55), 0 0 0 1px rgba(255,255,255,0.03)"
    )
    shadow_card_hover = (
        "0 8px 25px -5px rgba(37,99,235,0.10), 0 4px 10px -4px rgba(0,0,0,0.04)"
        if not dark else
        "0 8px 25px -5px rgba(96,165,250,0.12), 0 4px 10px -4px rgba(0,0,0,0.30)"
    )

    # Surface blur
    blur = "backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);"

    # Card surfaces
    card_bg = chrome.get("card_bg", chrome["chart_surface"])
    card_border = chrome.get("card_border", chrome["border"])
    input_bg = chrome.get("input_bg", chrome["chart_surface"])
    input_border = chrome.get("input_border", chrome["border"])
    input_focus = chrome.get("input_focus", accent)

    return f"""
<style>
/* ===== Google Fonts ===== */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700;9..40,800&display=swap');

/* ===== Root variables ===== */
:root, .stApp {{
    --background-color: {chrome["chart_surface"]};
    --secondary-background-color: {chrome["page_plane"]};
    --text-color: {chrome["text_primary"]};
    --primary-color: {accent};
    --riqf-surface: {chrome["chart_surface"]};
    --riqf-plane: {chrome["page_plane"]};
    --riqf-ink: {chrome["text_primary"]};
    --riqf-ink-secondary: {chrome["text_secondary"]};
    --riqf-ink-muted: {chrome["text_muted"]};
    --riqf-border: {chrome["border"]};
    --riqf-accent: {accent};
    --riqf-card-bg: {card_bg};
    --riqf-card-border: {card_border};
    --riqf-input-bg: {input_bg};
    --riqf-input-border: {input_border};
    --riqf-input-focus: {input_focus};
    --riqf-shadow-xs: {shadow_xs};
    --riqf-shadow-sm: {shadow_sm};
    --riqf-shadow-md: {shadow_md};
    --riqf-shadow-lg: {shadow_lg};
    --riqf-radius-sm: 8px;
    --riqf-radius-md: 12px;
    --riqf-radius-lg: 16px;
    --riqf-radius-xl: 20px;
    --riqf-transition: 0.2s cubic-bezier(0.4, 0, 0.2, 1);
    color-scheme: {"dark" if dark else "light"};
}}

/* ===== App background ===== */
.stApp {{
    background: {chrome["page_plane"]};
}}
[data-testid="stAppViewContainer"], [data-testid="stMain"] {{
    background: {chrome["page_plane"]};
}}
[data-testid="stHeader"] {{
    background: transparent;
}}

/* ===== Base typography ===== */
html, body, [class*="css"] {{
    font-family: {FONT_STACK};
    line-height: 1.6;
}}
h1, h2, h3, h4, h5, h6 {{
    font-family: {HEADING_FONT} !important;
}}

/* ===== Content container ===== */
.block-container {{
    padding-top: 2rem;
    padding-bottom: 3.5rem;
    max-width: 1200px;
}}

/* ===== Heading hierarchy ===== */
h1 {{
    font-size: 2.15rem !important;
    font-weight: 800 !important;
    letter-spacing: -0.03em !important;
    line-height: 1.15 !important;
    color: var(--riqf-ink) !important;
    margin-bottom: 0.3rem !important;
}}
h2 {{
    font-size: 1.4rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.025em !important;
    line-height: 1.25 !important;
    color: var(--riqf-ink) !important;
    margin-top: 2.5rem !important;
    margin-bottom: 0.65rem !important;
}}
h3 {{
    font-size: 1.1rem !important;
    font-weight: 600 !important;
    letter-spacing: -0.015em !important;
    color: var(--riqf-ink) !important;
    line-height: 1.35 !important;
}}
p, li, label, .stMarkdown {{
    color: var(--riqf-ink-secondary);
    line-height: 1.65;
}}
[data-testid="stCaptionContainer"], .stCaption {{
    color: var(--riqf-ink-muted) !important;
    font-size: 0.82rem !important;
}}

/* ===== Hero banner ===== */
.riqf-hero {{
    background: {hero_gradient};
    border-radius: var(--riqf-radius-xl);
    padding: 2.5rem 2.75rem;
    margin-bottom: 2rem;
    color: #ffffff;
    box-shadow: {shadow_hero};
    position: relative;
    overflow: hidden;
    border: 1px solid rgba(255,255,255,{"0.06" if dark else "0.08"});
}}
.riqf-hero::before {{
    content: '';
    position: absolute;
    inset: 0;
    background: {hero_shimmer};
    pointer-events: none;
}}
.riqf-hero::after {{
    content: '';
    position: absolute;
    top: -40%;
    right: -15%;
    width: 350px;
    height: 350px;
    background: radial-gradient(circle, rgba(255,255,255,0.05) 0%, transparent 70%);
    pointer-events: none;
}}
.riqf-hero h1 {{ color: #ffffff !important; font-weight: 800 !important; letter-spacing: -0.035em !important; }}
.riqf-hero p {{ color: rgba(255,255,255,0.80) !important; font-size: 1rem !important; line-height: 1.65 !important; margin-bottom: 0 !important; }}
.riqf-hero-eyebrow {{
    text-transform: uppercase;
    letter-spacing: 0.18em;
    font-size: 0.65rem;
    font-weight: 700;
    color: rgba(255,255,255,0.50);
    margin-bottom: 0.65rem;
    position: relative;
    z-index: 1;
}}

/* ===== Section header ===== */
.riqf-section-header {{
    display: flex;
    align-items: center;
    gap: 0.55rem;
    margin-top: 0.5rem;
    margin-bottom: 0.85rem;
}}
.riqf-section-header .riqf-icon {{ font-size: 1.3rem; line-height: 1; }}
.riqf-section-header h2 {{ margin: 0 !important; }}

/* ===== Card containers ===== */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background: var(--riqf-card-bg);
    border: 1px solid var(--riqf-card-border);
    border-radius: var(--riqf-radius-lg) !important;
    box-shadow: var(--riqf-shadow-sm);
    transition: box-shadow var(--riqf-transition), border-color var(--riqf-transition), transform var(--riqf-transition);
}}
[data-testid="stVerticalBlockBorderWrapper"]:hover {{
    box-shadow: var(--riqf-shadow-md);
    border-color: rgba({"96,165,250,0.15" if dark else "37,99,235,0.10"});
}}
[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"] {{
    gap: 0.6rem;
}}

/* ===== Risk badge ===== */
.riqf-badge {{
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.55rem 1.15rem;
    border-radius: 999px;
    font-weight: 700;
    font-size: 0.95rem;
    letter-spacing: 0.01em;
    color: #ffffff;
    box-shadow: 0 2px 8px rgba(0,0,0,0.12);
}}
.riqf-badge-dot {{
    width: 8px; height: 8px; border-radius: 50%;
    background: rgba(255,255,255,0.90);
    box-shadow: 0 0 0 2.5px rgba(255,255,255,0.20);
}}

/* ===== Callout / info box ===== */
.riqf-callout {{
    background: var(--riqf-card-bg);
    border-left: 3px solid var(--riqf-accent);
    border-radius: 0 var(--riqf-radius-sm) var(--riqf-radius-sm) 0;
    padding: 0.9rem 1.15rem;
    font-size: 0.88rem;
    color: var(--riqf-ink-secondary);
    box-shadow: var(--riqf-shadow-xs);
    border-top: 1px solid var(--riqf-card-border);
    border-right: 1px solid var(--riqf-card-border);
    border-bottom: 1px solid var(--riqf-card-border);
}}

/* ===== Metric tiles ===== */
[data-testid="stMetric"] {{
    background: var(--riqf-card-bg);
    border: 1px solid var(--riqf-card-border);
    border-radius: var(--riqf-radius-md);
    padding: 1rem 1.15rem 0.85rem 1.15rem;
    box-shadow: var(--riqf-shadow-xs);
    transition: box-shadow var(--riqf-transition), transform var(--riqf-transition), border-color var(--riqf-transition);
}}
[data-testid="stMetric"]:hover {{
    box-shadow: var(--riqf-shadow-md);
    transform: translateY(-1px);
    border-color: rgba({"96,165,250,0.15" if dark else "37,99,235,0.10"});
}}
[data-testid="stMetricValue"] {{
    font-variant-numeric: tabular-nums;
    color: var(--riqf-ink) !important;
    font-weight: 700 !important;
    letter-spacing: -0.025em;
}}
[data-testid="stMetricLabel"] {{
    color: var(--riqf-ink-muted) !important;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-size: 0.65rem !important;
}}

/* ===== Buttons ===== */
.stButton > button, .stDownloadButton > button {{
    border-radius: var(--riqf-radius-sm);
    font-weight: 600;
    font-family: {FONT_STACK};
    padding: 0.55rem 1.4rem;
    border: 1px solid var(--riqf-input-border);
    color: var(--riqf-ink);
    background: var(--riqf-surface);
    transition: all var(--riqf-transition);
    letter-spacing: 0.01em;
    font-size: 0.88rem;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{
    border-color: var(--riqf-accent);
    color: var(--riqf-accent);
    box-shadow: var(--riqf-shadow-sm);
}}
.stButton > button:active, .stDownloadButton > button:active {{
    transform: scale(0.98);
}}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {{
    background: linear-gradient(135deg, {accent} 0%, {"#3b82f6" if accent == "#2563eb" else accent} 100%);
    border: none;
    color: #ffffff;
    box-shadow: 0 2px 8px rgba({"37,99,235" if not dark else "96,165,250"},0.25);
    font-weight: 700;
}}
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {{
    box-shadow: 0 4px 14px rgba({"37,99,235" if not dark else "96,165,250"},0.35);
    transform: translateY(-1px);
}}
.stButton > button[kind="primary"]:active, .stDownloadButton > button[kind="primary"]:active {{
    transform: scale(0.98) translateY(0);
}}

/* ===== Form inputs ===== */
[data-testid="stTextInputRootElement"],
[data-testid="stNumberInputContainer"] {{
    background: var(--riqf-input-bg) !important;
    border: 1.5px solid var(--riqf-input-border) !important;
    border-radius: var(--riqf-radius-sm) !important;
    transition: border-color var(--riqf-transition), box-shadow var(--riqf-transition);
}}
[data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stNumberInputContainer"]:focus-within {{
    border-color: var(--riqf-input-focus) !important;
    box-shadow: 0 0 0 3px rgba({"37,99,235" if not dark else "96,165,250"},0.10) !important;
}}
[data-testid="stTextInputRootElement"] input,
[data-testid="stNumberInputContainer"] input {{
    color: var(--riqf-ink) !important;
    font-family: {FONT_STACK};
}}
[data-testid="stSelectbox"] [class*="ComboBox"] > div:first-child {{
    background: var(--riqf-input-bg) !important;
    border: 1.5px solid var(--riqf-input-border) !important;
    border-radius: var(--riqf-radius-sm) !important;
    transition: border-color var(--riqf-transition), box-shadow var(--riqf-transition);
}}
[data-testid="stSelectbox"] [class*="ComboBox"]:focus-within {{
    border-color: var(--riqf-input-focus) !important;
    box-shadow: 0 0 0 3px rgba({"37,99,235" if not dark else "96,165,250"},0.10) !important;
}}
[data-testid="stSelectbox"] input {{
    color: var(--riqf-ink) !important;
    font-family: {FONT_STACK};
}}

/* ===== Radio buttons ===== */
[data-testid="stRadio"] label {{
    color: var(--riqf-ink-secondary) !important;
    font-size: 0.88rem;
}}
[data-testid="stRadio"] [data-checked="true"] label {{
    color: var(--riqf-accent) !important;
    font-weight: 600;
}}

/* ===== Checkboxes ===== */
[data-testid="stCheckbox"] label {{
    color: var(--riqf-ink-secondary) !important;
}}

/* ===== Expanders ===== */
[data-testid="stExpander"] {{
    border: 1px solid var(--riqf-card-border) !important;
    border-radius: var(--riqf-radius-md) !important;
    box-shadow: var(--riqf-shadow-xs);
    overflow: hidden;
}}
[data-testid="stExpander"] summary {{
    background: var(--riqf-card-bg) !important;
    color: var(--riqf-ink) !important;
    font-weight: 600;
    font-family: {HEADING_FONT};
    padding: 0.8rem 1rem !important;
    transition: background var(--riqf-transition);
}}
[data-testid="stExpander"] summary:hover {{
    background: var(--riqf-hover_bg) !important;
}}
[data-testid="stExpanderDetails"] {{
    background: var(--riqf-plane) !important;
}}

/* ===== Inline code ===== */
p code, li code, span code {{
    background: var(--riqf-plane) !important;
    color: var(--riqf-accent) !important;
    border: 1px solid var(--riqf-card-border);
    border-radius: 5px;
    padding: 0.12em 0.4em;
    font-size: 0.85em;
    font-weight: 500;
}}

/* ===== Tabs ===== */
.stTabs [data-baseweb="tab-list"] {{
    gap: 0.3rem;
    background: transparent;
}}
.stTabs [data-baseweb="tab"] {{
    border-radius: var(--riqf-radius-sm) var(--riqf-radius-sm) 0 0;
    font-weight: 600;
    font-family: {HEADING_FONT};
    color: var(--riqf-ink-muted);
    padding: 0.6rem 1rem;
    transition: color var(--riqf-transition), background var(--riqf-transition);
    font-size: 0.88rem;
}}
.stTabs [data-baseweb="tab"]:hover {{
    color: var(--riqf-ink);
    background: var(--riqf-hover_bg);
}}
.stTabs [data-baseweb="tab"][aria-selected="true"] {{
    color: var(--riqf-accent);
    font-weight: 700;
}}
.stTabs [data-baseweb="tab-highlight"] {{
    background-color: var(--riqf-accent) !important;
}}
.stTabs [data-baseweb="tab-border"] {{
    background-color: var(--riqf-card-border) !important;
}}

/* ===== DataFrame ===== */
[data-testid="stDataFrame"] {{
    border: 1px solid var(--riqf-card-border);
    border-radius: var(--riqf-radius-md);
    overflow: hidden;
}}

/* ===== Tables ===== */
[data-testid="stTable"] {{
    border: 1px solid var(--riqf-card-border);
    border-radius: var(--riqf-radius-md);
    overflow: hidden;
    box-shadow: var(--riqf-shadow-xs);
}}
[data-testid="stTable"] table {{
    color: var(--riqf-ink-secondary);
    font-size: 0.85rem;
    font-family: {FONT_STACK};
}}
[data-testid="stTable"] thead th {{
    background: var(--riqf-plane) !important;
    color: var(--riqf-ink-muted) !important;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    font-size: 0.65rem !important;
    font-family: {HEADING_FONT};
    border-bottom: 2px solid var(--riqf-card-border) !important;
    padding: 0.7rem 0.9rem !important;
}}
[data-testid="stTable"] tbody td {{
    background: var(--riqf-surface) !important;
    border-bottom: 1px solid var(--riqf-card-border) !important;
    color: var(--riqf-ink-secondary) !important;
    padding: 0.65rem 0.9rem !important;
    font-variant-numeric: tabular-nums;
}}
[data-testid="stTable"] tbody tr:hover td {{
    background: var(--riqf-hover_bg) !important;
}}

/* ===== Sidebar ===== */
[data-testid="stSidebar"] {{
    background: var(--riqf-plane);
    border-right: 1px solid var(--riqf-card-border);
}}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{
    color: var(--riqf-ink-secondary);
}}

.riqf-sidebar-header {{
    display: flex;
    align-items: center;
    gap: 0.7rem;
    padding: 0.5rem 0.1rem 1rem 0.1rem;
    margin-bottom: 0.5rem;
    border-bottom: 1px solid var(--riqf-card-border);
}}
.riqf-sidebar-logo {{
    font-size: 1.8rem;
    line-height: 1;
    flex-shrink: 0;
    filter: drop-shadow(0 2px 4px rgba(0,0,0,0.12));
}}
.riqf-sidebar-title {{
    font-size: 1rem;
    font-weight: 800;
    color: var(--riqf-ink);
    line-height: 1.2;
    letter-spacing: -0.025em;
    font-family: {HEADING_FONT};
}}
.riqf-sidebar-subtitle {{
    font-size: 0.68rem;
    color: var(--riqf-ink-muted);
    line-height: 1.3;
    margin-top: 0.15rem;
    letter-spacing: 0.01em;
}}

/* Sidebar nav section labels */
[data-testid="stSidebarNav"] [data-testid="stSidebarNavSeparator"],
[data-testid="stSidebar"] [data-testid="stNavSectionHeader"] {{
    text-transform: uppercase;
    letter-spacing: 0.10em;
    font-size: 0.62rem !important;
    font-weight: 800 !important;
    font-family: {HEADING_FONT};
    color: var(--riqf-ink-muted) !important;
    opacity: 0.8;
}}
[data-testid="stSidebarNavLink"], [data-testid="stSidebar"] a[data-testid*="NavLink"] {{
    border-radius: var(--riqf-radius-sm) !important;
    font-weight: 550;
    color: var(--riqf-ink-secondary) !important;
    transition: all var(--riqf-transition);
    padding: 0.35rem 0.6rem !important;
}}
[data-testid="stSidebarNavLink"]:hover {{
    background: var(--riqf-hover_bg) !important;
    color: var(--riqf-ink) !important;
}}
[data-testid="stSidebarNavLink"][aria-current="page"] {{
    background: color-mix(in srgb, var(--riqf-accent) {"20%" if dark else "10%"}, transparent) !important;
    color: var(--riqf-accent) !important;
    font-weight: 700;
    box-shadow: inset 3px 0 0 var(--riqf-accent);
}}

.riqf-sidebar-footer {{
    margin-top: 1.2rem;
    padding-top: 0.9rem;
    border-top: 1px solid var(--riqf-card-border);
    font-size: 0.68rem;
    color: var(--riqf-ink-muted);
    line-height: 1.6;
}}
.riqf-sidebar-footer b {{ color: var(--riqf-ink-secondary); font-weight: 600; }}

/* Sidebar segmented control */
[data-testid="stSidebar"] [data-testid="stSegmentedControl"] {{
    margin-bottom: 0.7rem;
}}

/* ===== Horizontal rules ===== */
hr {{ margin: 2rem 0 !important; opacity: 0.3; border-color: var(--riqf-card-border); }}

/* ===== Scrollbar ===== */
::-webkit-scrollbar {{ width: 7px; height: 7px; }}
::-webkit-scrollbar-track {{ background: transparent; }}
::-webkit-scrollbar-thumb {{
    background: var(--riqf-input-border);
    border-radius: 999px;
}}
::-webkit-scrollbar-thumb:hover {{
    background: var(--riqf-ink-muted);
}}

/* ===== Page-specific: navigation cards on Home ===== */
.riqf-nav-card {{
    display: block;
    text-decoration: none;
    color: inherit;
    padding: 1.4rem;
    border-radius: var(--riqf-radius-lg);
    background: var(--riqf-card-bg);
    border: 1px solid var(--riqf-card-border);
    transition: all var(--riqf-transition);
    height: 100%;
    box-shadow: var(--riqf-shadow-xs);
}}
.riqf-nav-card:hover {{
    border-color: var(--riqf-accent);
    box-shadow: {shadow_card_hover};
    transform: translateY(-2px);
}}
.riqf-nav-card .riqf-nav-card-title {{
    display: block;
    font-family: {HEADING_FONT};
    font-weight: 700;
    font-size: 1.1rem;
    color: var(--riqf-ink);
    margin-bottom: 0.35rem;
}}
.riqf-nav-card .riqf-nav-link {{
    display: block;
    color: var(--riqf-accent);
    font-weight: 600;
    font-size: 0.88rem;
    line-height: 1.45;
    text-decoration: none;
    transition: all var(--riqf-transition);
}}
.riqf-nav-card .riqf-nav-link:first-of-type {{
    margin-top: 0.55rem;
}}
.riqf-nav-card .riqf-nav-link:hover {{
    text-decoration: underline;
}}

/* ===== Formula display ===== */
.stLatex {{
    background: var(--riqf-card-bg);
    border: 1px solid var(--riqf-card-border);
    border-radius: var(--riqf-radius-md);
    padding: 1.2rem 1.5rem;
    margin: 0.75rem 0;
    box-shadow: var(--riqf-shadow-xs);
    text-align: center;
}}

/* ===== Success / warning / error messages ===== */
[data-testid="stAlert"] {{
    border-radius: var(--riqf-radius-md) !important;
    font-size: 0.88rem !important;
}}

/* ===== Focus-visible ring for keyboard nav ===== */
:focus-visible {{
    outline: 2px solid var(--riqf-accent);
    outline-offset: 2px;
}}

/* ===== Separator ===== */
[data-testid="stVerticalBlockBorderWrapper"] hr {{
    margin: 1rem 0 !important;
}}

/* ===== Slider ===== */
[data-testid="stSlider"] label {{
    color: var(--riqf-ink-secondary) !important;
    font-size: 0.85rem;
}}
</style>
"""


def inject_css() -> None:
    import streamlit as st
    chrome = get_chrome()
    categorical = get_categorical()
    st.markdown(_build_custom_css(chrome, categorical, is_dark()), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------

def risk_badge_html(label: str) -> str:
    color = STATUS.get(label, "#9E9E9E")
    return (
        f'<span class="riqf-badge" style="background:{color};">'
        f'<span class="riqf-badge-dot"></span>{label} risk</span>'
    )


def section_header_html(icon: str, text: str) -> str:
    return (
        f'<div class="riqf-section-header">'
        f'<span class="riqf-icon">{icon}</span>'
        f'<h2>{text}</h2>'
        f'</div>'
    )


def sidebar_header_html() -> str:
    return (
        '<div class="riqf-sidebar-header">'
        '<div class="riqf-sidebar-logo">🛡️</div>'
        '<div>'
        '<div class="riqf-sidebar-title">RIQF Tool</div>'
        '<div class="riqf-sidebar-subtitle">Ransomware Impact Quantification</div>'
        '</div>'
        '</div>'
    )


def sidebar_footer_html() -> str:
    return (
        '<div class="riqf-sidebar-footer">'
        '<b>MSc Applied Research Project</b><br>'
        'Dublin Business School · 2026<br>'
        'n=7 case studies · JBS Foods (2021)'
        '</div>'
    )


def md_safe(text: str) -> str:
    """Escape characters that Streamlit's markdown renderer treats specially
    in plain prose text (not intended as markdown/LaTeX)."""
    return text.replace("$", r"\$")
