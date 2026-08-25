import pytest

from riqf.calculator import calculate_riqf
from riqf.classifier import classify_normalized
from riqf.config import load_risk_thresholds, load_weights
from riqf.data_processor import validate_incident_input
from riqf.report import PDF_AVAILABLE, generate_pdf_report, generate_summary_report


@pytest.fixture(scope="module")
def assessed():
    weights = load_weights()
    risk_config = load_risk_thresholds()
    incident = validate_incident_input(
        organization="Report Test Co",
        industry="Manufacturing",
        downtime_hours=150,
        recovery_cost_usd=2_500_000,
        records_leaked=8000,
        data_sensitivity_level="High",
        backup_status="No",
        network_segmentation="No",
        cybersecurity_maturity_nist=1,
        incident_year=2024,
        financial_loss_usd=6_000_000,
        incident_severity="High",
        additional_notes="Test note for report generation.",
    )
    result = calculate_riqf(incident, weights)
    classification = classify_normalized(result.impact_score, risk_config)
    return result, classification, incident


REQUIRED_SECTIONS = [
    "## Organization Information",
    "## Input Summary",
    "## Calculated RIQF Score",
    "## Risk Category",
    "## Key Findings",
    "## Risk Interpretation",
    "## Recommended Improvements",
    "## Assessment Date",
]


def test_summary_report_contains_all_required_sections(assessed):
    result, classification, incident = assessed
    report_md = generate_summary_report(result, classification, incident)
    for section in REQUIRED_SECTIONS:
        assert section in report_md


def test_summary_report_includes_input_summary_values(assessed):
    result, classification, incident = assessed
    report_md = generate_summary_report(result, classification, incident)
    assert "Report Test Co" in report_md
    assert "2024" in report_md
    assert "Test note for report generation." in report_md


def test_summary_report_recommends_backup_and_segmentation_improvements(assessed):
    """incident has backup_status=No and network_segmentation=No, so both should
    surface as recommendations - a light behavioral check on the rule-based logic."""
    result, classification, incident = assessed
    report_md = generate_summary_report(result, classification, incident)
    assert "backup" in report_md.lower()
    assert "segmentation" in report_md.lower()


@pytest.mark.skipif(not PDF_AVAILABLE, reason="fpdf2 not installed in this environment")
def test_pdf_report_returns_valid_pdf_bytes(assessed):
    result, classification, incident = assessed
    pdf_bytes = generate_pdf_report(result, classification, incident)
    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000
