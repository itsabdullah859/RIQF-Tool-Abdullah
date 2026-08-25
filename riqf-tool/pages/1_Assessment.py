"""Assessment page: score a case study, a custom (what-if) incident, or a row
from an uploaded incident file."""

import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from riqf.calculator import calculate_riqf  # noqa: E402
from riqf.classifier import classify  # noqa: E402
from riqf.config import load_risk_thresholds, load_weights  # noqa: E402
from riqf.data_loader import (  # noqa: E402
    UploadValidationError,
    get_incident,
    list_case_studies,
    load_incidents,
    load_uploaded_dataset,
)
from riqf.data_processor import (  # noqa: E402
    VALID_BACKUP_STATUSES,
    VALID_SEGMENTATION_STATUSES,
    VALID_SENSITIVITY_LEVELS,
    VALID_SEVERITY_LEVELS,
    InputValidationError,
    incident_input_from_row,
    validate_incident_input,
)
from riqf.theme import inject_css, md_safe, section_header_html  # noqa: E402


@st.cache_resource
def get_weights():
    return load_weights()


@st.cache_resource
def get_risk_thresholds():
    return load_risk_thresholds()


@st.cache_data
def get_incidents():
    return load_incidents()


INDUSTRIES = [
    "Food & Agriculture",
    "Energy",
    "Hospitality-Gaming",
    "Manufacturing",
    "Healthcare",
    "Automotive-IT Services",
    "Other",
]


def run_and_store(incident, weights, risk_config, alpha_override=None, beta_override=None, method="normalized", reference_scores=None):
    result = calculate_riqf(incident, weights, alpha_override=alpha_override, beta_override=beta_override)
    classification = classify(result.impact_score, method, risk_config, reference_scores=reference_scores)
    st.session_state["last_result"] = result
    st.session_state["last_classification"] = classification
    st.session_state["last_incident"] = incident


def main() -> None:
    inject_css()

    st.markdown(
        '<div class="riqf-hero" style="padding:2rem 2.5rem;">'
        '<div class="riqf-hero-eyebrow">Run a new assessment</div>'
        '<h1 style="font-size:1.85rem !important;">\U0001f4dd Assessment</h1>'
        "<p>Score a known case study, enter a custom incident, or upload your own "
        "incident data to run a what-if RIQF assessment.</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    weights = get_weights()
    risk_config = get_risk_thresholds()
    incidents_df = get_incidents()

    mode = st.radio(
        "Mode",
        ["Select a case study", "Enter a custom incident", "Upload incident file (CSV/Excel)"],
        horizontal=True,
    )

    with st.expander("\u2699\ufe0f Advanced: override alpha / beta / classification method", expanded=False):
        adv_col1, adv_col2, adv_col3 = st.columns(3)
        use_alpha_override = adv_col1.checkbox("Override alpha (USD/hour)")
        alpha_override = (
            adv_col1.number_input("alpha override", min_value=0.0, value=float(weights.global_default_alpha_usd_per_hour), step=1000.0)
            if use_alpha_override
            else None
        )
        use_beta_override = adv_col2.checkbox("Override beta (USD/record)")
        beta_override = (
            adv_col2.number_input("beta override", min_value=0.0, value=float(weights.beta_default_usd_per_record), step=10.0)
            if use_beta_override
            else None
        )
        method = adv_col3.selectbox(
            "Classification method",
            ["normalized", "quartile"],
            index=0 if risk_config.default_method == "normalized" else 1,
            help="'normalized' works for any custom incident. 'quartile' compares against the case-study dataset's own distribution.",
        )
        st.caption(
            "alpha source: " + md_safe(weights.global_default_derivation_note)
            if not use_alpha_override
            else "Using your manual alpha override."
        )
        st.caption(
            "beta source: " + md_safe(weights.beta_derivation_note)
            if not use_beta_override
            else "Using your manual beta override."
        )

    st.markdown(section_header_html("\U0001f4ce", "Incident Details"), unsafe_allow_html=True)
    with st.container(border=True):
        _render_incident_form(mode, incidents_df, weights, risk_config, alpha_override, beta_override, method)


def _render_incident_form(mode, incidents_df, weights, risk_config, alpha_override, beta_override, method) -> None:
    if mode == "Select a case study":
        org = st.selectbox("Case study", list_case_studies(incidents_df))
        row = get_incident(org, incidents_df)
        preview_cols = [
            "organization", "industry", "year", "country_region", "ransomware_family",
            "downtime_hours", "recovery_cost_usd", "records_leaked",
            "network_segmentation", "cybersecurity_maturity_nist",
        ]
        st.table(row[preview_cols].to_frame().T.reset_index(drop=True))

        if st.button("Run Assessment", type="primary"):
            try:
                incident = incident_input_from_row(row)
                from riqf.calculator import batch_calculate

                reference_scores = batch_calculate(incidents_df, weights)["impact_score"]
                run_and_store(
                    incident, weights, risk_config,
                    alpha_override=alpha_override, beta_override=beta_override,
                    method=method, reference_scores=reference_scores,
                )
                st.switch_page("pages/2_Results.py")
            except InputValidationError as exc:
                st.error(str(exc))

    elif mode == "Enter a custom incident":
        st.markdown("#### Custom Incident Inputs")
        c1, c2 = st.columns(2)
        organization = c1.text_input("Incident / organization name", value="")
        industry = c2.selectbox("Industry", INDUSTRIES)

        c3, c4 = st.columns(2)
        downtime_hours = c3.number_input("Downtime (hours)", min_value=0.0, value=24.0, step=1.0)
        recovery_cost_usd = c4.number_input("Recovery cost (USD)", min_value=0.0, value=1_000_000.0, step=10000.0)

        c5, c6 = st.columns(2)
        records_leaked = c5.number_input("Records leaked", min_value=0, value=0, step=100)
        data_sensitivity_level = c6.selectbox("Data sensitivity level", sorted(VALID_SENSITIVITY_LEVELS, key=lambda x: ["None", "Low", "Medium", "High", "Critical"].index(x)))

        c7, c8, c9 = st.columns(3)
        backup_status = c7.selectbox("Backup status", sorted(VALID_BACKUP_STATUSES))
        network_segmentation = c8.selectbox("Network segmentation", sorted(VALID_SEGMENTATION_STATUSES))
        maturity = c9.slider("NIST CSF maturity tier (1=Partial, 4=Adaptive)", 1, 4, 2)

        st.markdown("##### Additional Context (optional \u2014 shown in the report, not used in the ImpactScore)")
        c10, c11, c12 = st.columns(3)
        incident_year = c10.number_input(
            "Incident year", min_value=1990, max_value=datetime.now().year + 1,
            value=datetime.now().year, step=1,
        )
        financial_loss_usd = c11.number_input(
            "Estimated financial loss (USD)", min_value=0.0, value=0.0, step=10000.0,
            help="Broader business/revenue loss beyond recovery cost, where known. Informational only \u2014 not a term in the RIQF formula.",
        )
        severity_choice = c12.selectbox("Incident severity", ["Not specified"] + sorted(VALID_SEVERITY_LEVELS, key=lambda x: ["Low", "Medium", "High", "Critical"].index(x)))
        additional_notes = st.text_area("Additional notes", value="", placeholder="Any extra context about this incident (optional).")

        if st.button("Run Assessment", type="primary"):
            try:
                incident = validate_incident_input(
                    organization=organization,
                    industry=None if industry == "Other" else industry,
                    downtime_hours=downtime_hours,
                    recovery_cost_usd=recovery_cost_usd,
                    records_leaked=records_leaked,
                    data_sensitivity_level=data_sensitivity_level,
                    backup_status=backup_status,
                    network_segmentation=network_segmentation,
                    cybersecurity_maturity_nist=maturity,
                    incident_year=int(incident_year),
                    financial_loss_usd=financial_loss_usd or None,
                    incident_severity=None if severity_choice == "Not specified" else severity_choice,
                    additional_notes=additional_notes or None,
                )
                reference_scores = None
                if method == "quartile":
                    from riqf.calculator import batch_calculate

                    reference_scores = batch_calculate(incidents_df, weights)["impact_score"]
                run_and_store(
                    incident, weights, risk_config,
                    alpha_override=alpha_override, beta_override=beta_override,
                    method=method, reference_scores=reference_scores,
                )
                st.switch_page("pages/2_Results.py")
            except InputValidationError as exc:
                st.error(str(exc))

    else:
        _render_upload_form(weights, risk_config, alpha_override, beta_override, method, incidents_df)


def _render_upload_form(weights, risk_config, alpha_override, beta_override, method, incidents_df) -> None:
    st.markdown("#### Upload Incident Data")
    st.caption(
        "Accepts .csv, .xlsx, or .xls. Column names are matched leniently (e.g. "
        "'Downtime (Hours)', 'Recovery Cost', 'Backup Readiness' are all recognized). "
        "See `data/sample_upload_template.csv` for a ready-made example."
    )
    with open(Path(__file__).resolve().parent.parent / "data" / "sample_upload_template.csv", "rb") as f:
        st.download_button(
            "\u2b07\ufe0f Download sample template",
            data=f.read(),
            file_name="sample_upload_template.csv",
            mime="text/csv",
        )

    uploaded_file = st.file_uploader("Upload incident file", type=["csv", "xlsx", "xls"])
    if uploaded_file is None:
        return

    try:
        df = load_uploaded_dataset(uploaded_file, filename=uploaded_file.name)
    except UploadValidationError as exc:
        st.error(str(exc))
        return

    st.success(f"Loaded {len(df)} row(s) from '{uploaded_file.name}'.")
    st.table(df.head(10).reset_index(drop=True))

    if len(df) > 1:
        row_labels = [f"Row {i + 1} \u2014 {row.get('organization', 'Unnamed')}" for i, row in df.iterrows()]
        chosen = st.selectbox("Which row do you want to assess?", row_labels)
        row = df.iloc[row_labels.index(chosen)]
    else:
        row = df.iloc[0]

    if st.button("Run Assessment", type="primary"):
        try:
            incident = incident_input_from_row(row)
            reference_scores = None
            if method == "quartile":
                from riqf.calculator import batch_calculate

                reference_scores = batch_calculate(incidents_df, weights)["impact_score"]
            run_and_store(
                incident, weights, risk_config,
                alpha_override=alpha_override, beta_override=beta_override,
                method=method, reference_scores=reference_scores,
            )
            st.switch_page("pages/2_Results.py")
        except InputValidationError as exc:
            st.error(str(exc))


main()
