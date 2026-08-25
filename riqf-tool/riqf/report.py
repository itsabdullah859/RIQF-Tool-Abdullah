"""Summary Report Module.

Generates a human-readable Markdown report and (where feasible) a PDF report for
a single RIQF assessment result. No Streamlit dependency - returns plain
strings/bytes, called from pages/2_Results.py.

Report sections (Organization Information, Input Summary, Calculated RIQF Score,
Risk Category, Key Findings, Risk Interpretation, Recommended Improvements,
Assessment Date) mirror the brief's reporting requirements. Key Findings, Risk
Interpretation, and Recommended Improvements are all auto-derived, rule-based
text driven off the already-validated IncidentInput/RIQFResult/ClassificationResult
- nothing here re-derives or overrides the ImpactScore itself.

PDF export uses fpdf2 (pure Python, core Helvetica font, no compiled rasterizer)
rather than rasterizing the Plotly charts (which would need kaleido, a compiled
dependency) or matplotlib - the same native-dependency risk that was already hit
once on this machine and documented in docs/architecture.md ("Why Plotly, not
matplotlib"). The PDF's component-breakdown "chart" is hand-drawn with fpdf2's
own rect() primitives instead. If fpdf2 itself is unavailable, PDF_AVAILABLE is
False and pages/2_Results.py hides the PDF download button rather than crashing.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from riqf.theme import CATEGORICAL_LIGHT, STATUS

if TYPE_CHECKING:
    from riqf.calculator import RIQFResult
    from riqf.classifier import ClassificationResult
    from riqf.data_processor import IncidentInput

try:
    from fpdf import FPDF

    PDF_AVAILABLE = True
except ImportError:  # pragma: no cover - exercised only if fpdf2 isn't installed
    PDF_AVAILABLE = False


def _fmt_usd(value) -> str:
    if value is None:
        return "Not specified"
    return f"${value:,.2f}"


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    hex_str = hex_str.lstrip("#")
    return tuple(int(hex_str[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _dominant_component(result: "RIQFResult") -> tuple[str, float, float]:
    """Return (label, value, pct) for whichever of TTR/leakage/recovery-cost
    contributes the largest share of the ImpactScore."""
    components = [
        ("Downtime cost (TTR x alpha)", result.ttr_component, result.ttr_pct),
        ("Data leakage cost (L x beta)", result.leakage_component, result.leakage_pct),
        ("Recovery cost (RC)", result.recovery_cost, result.recovery_cost_pct),
    ]
    return max(components, key=lambda c: c[1])


def _input_summary_lines(incident: "IncidentInput") -> list[str]:
    return [
        f"Organization: {incident.organization}",
        f"Industry: {incident.industry or 'Not specified'}",
        f"Incident year: {incident.incident_year if incident.incident_year is not None else 'Not specified'}",
        f"Downtime: {incident.downtime_hours:,.1f} hours",
        f"Recovery cost: {_fmt_usd(incident.recovery_cost_usd)}",
        "Estimated financial loss: "
        + (_fmt_usd(incident.financial_loss_usd) if incident.financial_loss_usd is not None else "Not specified"),
        f"Records leaked: {incident.records_leaked:,}",
        f"Data sensitivity level: {incident.data_sensitivity_level}",
        f"Backup status: {incident.backup_status}",
        f"Network segmentation: {incident.network_segmentation}",
        "Cybersecurity maturity (NIST CSF tier): "
        + (str(incident.cybersecurity_maturity_nist) if incident.cybersecurity_maturity_nist is not None else "Not specified"),
        f"Incident severity: {incident.incident_severity or 'Not specified'}",
        f"Additional notes: {incident.additional_notes or 'None provided'}",
    ]


def _key_findings(result: "RIQFResult", classification: "ClassificationResult") -> list[str]:
    name, value, pct = _dominant_component(result)
    findings = [
        f"{name} is the dominant driver of this ImpactScore, accounting for {pct}% of the total ({_fmt_usd(value)}).",
        f"This incident classifies as {classification.label} risk under the '{classification.method}' method.",
    ]
    if classification.method == "normalized" and classification.normalized_value is not None:
        findings.append(f"Normalized score: {classification.normalized_value:.1f} / 100 on the tool's fixed reference scale.")
    if classification.method == "quartile" and classification.percentile is not None:
        findings.append(f"This incident sits at the {classification.percentile:.0f}th percentile of ImpactScore among the case-study dataset.")
    if result.leakage_component > 0:
        findings.append("Data exfiltration contributed materially to the score; leakage cost scales with both record volume and data sensitivity.")
    return findings


_RISK_INTERPRETATION = {
    "Low": "The estimated financial impact is comparatively contained. Standard operational "
    "resilience practices are likely sufficient, but should still be reviewed periodically.",
    "Medium": "The estimated financial impact is moderate. Targeted improvements to backup and "
    "recovery capability would meaningfully reduce exposure.",
    "High": "The estimated financial impact is substantial relative to the comparator case "
    "studies. Ransomware readiness should be treated as a priority investment area.",
    "Critical": "The estimated financial impact is severe, comparable to the largest publicly "
    "documented ransomware incidents in this dataset. Immediate investment in prevention, "
    "containment, and recovery capability is warranted.",
}


def _risk_interpretation(label: str) -> str:
    return _RISK_INTERPRETATION.get(label, "Risk category could not be interpreted.")


def _recommended_improvements(incident: "IncidentInput", classification: "ClassificationResult") -> list[str]:
    recs: list[str] = []

    if incident.backup_status in ("No", "Unknown"):
        recs.append(
            "Implement (or verify) regular, tested, offline/immutable backups — the factor most "
            "consistently associated with faster, lower-cost recoveries in the case-study dataset."
        )
    elif incident.backup_status == "Partial":
        recs.append("Extend backup coverage from partial to full, and test restoration regularly, to further reduce recovery time and cost.")

    if incident.network_segmentation in ("No", "Unknown"):
        recs.append("Implement network segmentation between IT and OT/critical systems to contain lateral movement and limit the scale of an incident.")
    elif incident.network_segmentation == "Partial":
        recs.append("Extend network segmentation coverage — partial segmentation only partially limits an attacker's ability to spread.")

    if incident.cybersecurity_maturity_nist is not None and incident.cybersecurity_maturity_nist <= 2:
        recs.append(
            "Invest in maturing the organization's NIST CSF tier (e.g. MFA coverage, patch cadence, "
            "incident response planning) — lower-maturity organizations in this dataset experienced "
            "disproportionately larger ImpactScores."
        )

    if incident.data_sensitivity_level in ("High", "Critical") and incident.records_leaked > 0:
        recs.append("Given the sensitivity of the data at risk, prioritize data minimization, encryption at rest, and access control review to reduce future leakage exposure.")

    if classification.label in ("High", "Critical"):
        recs.append("Given the overall risk category, ensure cyber insurance coverage and an incident-response retainer are in place ahead of any future incident.")

    if not recs:
        recs.append("No specific gaps were flagged from the inputs provided; continue routine review of backup, segmentation, and maturity posture.")

    return recs


def generate_summary_report(
    result: "RIQFResult",
    classification: "ClassificationResult",
    incident: "IncidentInput",
) -> str:
    """Build the full Markdown assessment report: Organization Information, Input
    Summary, Calculated RIQF Score, Risk Category, Key Findings, Risk
    Interpretation, Recommended Improvements, Formula & Component Breakdown,
    Weights Used, Assessment Date."""
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = [
        f"# RIQF Assessment Report — {result.organization}",
        "",
        f"_Generated {generated_at} by the RIQF Assessment & Visualization Tool_",
        "",
        "## Organization Information",
        "",
        f"- **Organization:** {result.organization}",
        f"- **Industry:** {result.industry or 'Not specified'}",
        f"- **Incident year:** {result.incident_year if result.incident_year is not None else 'Not specified'}",
        "",
        "## Input Summary",
        "",
    ]
    lines += [f"- {line}" for line in _input_summary_lines(incident)]

    lines += [
        "",
        "## Calculated RIQF Score",
        "",
        f"- **ImpactScore:** {_fmt_usd(result.impact_score)}",
        "",
        "## Risk Category",
        "",
        f"- **Risk Category:** {classification.label} (classified via `{classification.method}` method)",
    ]
    if classification.method == "normalized" and classification.normalized_value is not None:
        lines.append(f"- **Normalized score:** {classification.normalized_value:.1f} / 100")
    if classification.method == "quartile" and classification.percentile is not None:
        lines.append(f"- **Percentile vs. dataset:** {classification.percentile:.0f}th percentile")

    lines += ["", "## Key Findings", ""]
    lines += [f"- {finding}" for finding in _key_findings(result, classification)]

    lines += ["", "## Risk Interpretation", "", _risk_interpretation(classification.label)]

    lines += ["", "## Recommended Improvements", ""]
    lines += [f"- {rec}" for rec in _recommended_improvements(incident, classification)]

    lines += [
        "",
        "## Formula & Component Breakdown",
        "",
        "`ImpactScore = (TTR x alpha) + (L x beta) + RC`",
        "",
        "| Component | Value | % of ImpactScore |",
        "|---|---|---|",
        f"| TTR x alpha (downtime cost) | {_fmt_usd(result.ttr_component)} | {result.ttr_pct}% |",
        f"| L x beta (leakage cost) | {_fmt_usd(result.leakage_component)} | {result.leakage_pct}% |",
        f"| Recovery Cost (RC) | {_fmt_usd(result.recovery_cost)} | {result.recovery_cost_pct}% |",
        "",
        "## Weights Used",
        "",
        f"- alpha (production loss ratio): {_fmt_usd(result.alpha_used)} / hour"
        + (f" (industry: {result.industry})" if result.industry else " (global default)"),
        f"- beta (exfiltration weight): {_fmt_usd(result.beta_used)} / record",
        f"- leakage scaling method: `{result.leakage_method}`",
        "",
        "## Assessment Date",
        "",
        generated_at,
        "",
        "---",
        "_Weights and classification thresholds are configurable, evidence-based "
        "assumptions — see `config/weights.yaml`, `config/risk_thresholds.yaml`, and "
        "the About page for full derivation notes and source citations. This is a "
        "small-sample (n=7) comparative tool for MSc dissertation purposes, not a "
        "certified enterprise risk-scoring product._",
    ]

    return "\n".join(lines)


def report_to_bytes(report_markdown: str) -> bytes:
    """Encode a report string for st.download_button."""
    return report_markdown.encode("utf-8")


# ---------------------------------------------------------------------------
# PDF export
# ---------------------------------------------------------------------------

_PDF_CHAR_MAP = {
    "→": "->",
    "–": "-",
    "—": "--",
    "‘": "'",
    "’": "'",
    "“": '"',
    "”": '"',
    "×": "x",
    "…": "...",
}


def _pdf_safe(text: str) -> str:
    """Core PDF fonts (Helvetica) only cover Latin-1. Normalize the common
    typographic characters used elsewhere in this app's Markdown/UI text, then
    fall back to '?' for anything else Latin-1 can't represent (e.g. emoji)."""
    text = str(text)
    for unicode_char, ascii_char in _PDF_CHAR_MAP.items():
        text = text.replace(unicode_char, ascii_char)
    return text.encode("latin-1", "replace").decode("latin-1")


def _draw_breakdown_bar(pdf: "FPDF", result: "RIQFResult", width: float = 190.0, height: float = 8.0) -> None:
    """Hand-drawn 3-segment horizontal stacked bar (TTR/leakage/recovery cost),
    using the same categorical slots as riqf.charts.impact_score_breakdown_chart
    (blue/green/magenta) — vector rect() fills, no image/rasterization library."""
    total = result.impact_score if result.impact_score else 1.0
    x0, y0 = pdf.get_x(), pdf.get_y()
    segments = [
        (result.ttr_component, CATEGORICAL_LIGHT["blue"]),
        (result.leakage_component, CATEGORICAL_LIGHT["green"]),
        (result.recovery_cost, CATEGORICAL_LIGHT["magenta"]),
    ]
    x = x0
    for value, hex_color in segments:
        seg_width = max(width * (value / total), 0.0) if total else 0.0
        if seg_width > 0:
            r, g, b = _hex_to_rgb(hex_color)
            pdf.set_fill_color(r, g, b)
            pdf.rect(x, y0, seg_width, height, style="F")
        x += seg_width
    pdf.set_draw_color(150, 150, 150)
    pdf.rect(x0, y0, width, height, style="D")
    pdf.set_xy(x0, y0 + height + 3)


def generate_pdf_report(
    result: "RIQFResult",
    classification: "ClassificationResult",
    incident: "IncidentInput",
) -> bytes:
    """Build a PDF mirroring generate_summary_report()'s sections. Raises
    RuntimeError if fpdf2 isn't installed (see PDF_AVAILABLE) — callers should
    check that flag before offering a PDF download button."""
    if not PDF_AVAILABLE:
        raise RuntimeError("fpdf2 is not installed; PDF export is unavailable in this environment.")

    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(10, 12, 10)
    pdf.add_page()

    def _mc(height: float, text: str) -> None:
        # fpdf2's multi_cell(w=0, ...) defaults to leaving the cursor at the RIGHT
        # margin (not the left) once the text ends - the next call then has zero
        # width left and raises FPDFException. Force it back to the left margin /
        # next line explicitly after every call.
        pdf.multi_cell(0, height, text, new_x="LMARGIN", new_y="NEXT")

    def h1(text: str) -> None:
        pdf.set_font("Helvetica", "B", 16)
        pdf.set_text_color(20, 20, 20)
        _mc(9, _pdf_safe(text))

    def h2(text: str) -> None:
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(30, 30, 30)
        _mc(7, _pdf_safe(text))
        pdf.set_draw_color(200, 200, 200)
        pdf.line(pdf.get_x(), pdf.get_y(), pdf.get_x() + 190, pdf.get_y())
        pdf.ln(2)

    def body(text: str) -> None:
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(40, 40, 40)
        _mc(6, _pdf_safe(text))

    def bullets(items: list[str]) -> None:
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(40, 40, 40)
        for item in items:
            _mc(6, _pdf_safe(f"- {item}"))

    h1(f"RIQF Assessment Report - {result.organization}")
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(100, 100, 100)
    _mc(5, _pdf_safe(f"Generated {generated_at} by the RIQF Assessment & Visualization Tool"))

    h2("Organization Information")
    bullets(
        [
            f"Organization: {result.organization}",
            f"Industry: {result.industry or 'Not specified'}",
            f"Incident year: {result.incident_year if result.incident_year is not None else 'Not specified'}",
        ]
    )

    h2("Input Summary")
    bullets(_input_summary_lines(incident))

    h2("Calculated RIQF Score & Risk Category")
    pdf.set_font("Helvetica", "B", 12)
    r, g, b = _hex_to_rgb(STATUS.get(classification.label, "#000000"))
    pdf.set_text_color(r, g, b)
    _mc(7, _pdf_safe(f"ImpactScore: {_fmt_usd(result.impact_score)}   |   Risk Category: {classification.label}"))
    pdf.set_text_color(40, 40, 40)
    extra = []
    if classification.method == "normalized" and classification.normalized_value is not None:
        extra.append(f"Normalized score: {classification.normalized_value:.1f} / 100")
    if classification.method == "quartile" and classification.percentile is not None:
        extra.append(f"Percentile vs. dataset: {classification.percentile:.0f}th")
    if extra:
        body("  |  ".join(extra))

    h2("Component Breakdown")
    _draw_breakdown_bar(pdf, result)
    bullets(
        [
            f"TTR x alpha (downtime cost): {_fmt_usd(result.ttr_component)} ({result.ttr_pct}%)",
            f"L x beta (leakage cost): {_fmt_usd(result.leakage_component)} ({result.leakage_pct}%)",
            f"Recovery Cost (RC): {_fmt_usd(result.recovery_cost)} ({result.recovery_cost_pct}%)",
        ]
    )

    h2("Key Findings")
    bullets(_key_findings(result, classification))

    h2("Risk Interpretation")
    body(_risk_interpretation(classification.label))

    h2("Recommended Improvements")
    bullets(_recommended_improvements(incident, classification))

    h2("Weights Used")
    bullets(
        [
            f"alpha (production loss ratio): {_fmt_usd(result.alpha_used)} / hour"
            + (f" (industry: {result.industry})" if result.industry else " (global default)"),
            f"beta (exfiltration weight): {_fmt_usd(result.beta_used)} / record",
            f"Leakage scaling method: {result.leakage_method}",
        ]
    )

    h2("Assessment Date")
    body(generated_at)

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(120, 120, 120)
    _mc(
        5,
        _pdf_safe(
            "Weights and classification thresholds are configurable, evidence-based assumptions - "
            "see config/weights.yaml, config/risk_thresholds.yaml, and the About page for full "
            "derivation notes and source citations. This is a small-sample (n=7) comparative tool "
            "for MSc dissertation purposes, not a certified enterprise risk-scoring product."
        ),
    )

    return bytes(pdf.output())
