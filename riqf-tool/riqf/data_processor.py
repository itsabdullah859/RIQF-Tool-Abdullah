"""Data Processing Module.

Validates and cleans both the batch dataset (incidents.csv) and one-off user input
from the Assessment page's "custom incident" form. Kept separate from data_loader
(which only reads/validates the on-disk CSV) so the same validation rules can be
reused for interactively entered data.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import pandas as pd

VALID_SENSITIVITY_LEVELS = {"None", "Low", "Medium", "High", "Critical"}
VALID_BACKUP_STATUSES = {"No", "Partial", "Full", "Unknown"}
VALID_SEGMENTATION_STATUSES = {"No", "Partial", "Yes", "Unknown"}
VALID_SEVERITY_LEVELS = {"Low", "Medium", "High", "Critical"}
MIN_INCIDENT_YEAR = 1990


class InputValidationError(ValueError):
    """Raised when user-entered incident data fails validation."""


@dataclass
class IncidentInput:
    """Validated, cleaned representation of a (custom or case-study) incident,
    ready to hand to riqf.calculator.calculate_riqf()."""

    organization: str
    industry: Optional[str]
    downtime_hours: float
    recovery_cost_usd: float
    records_leaked: int
    data_sensitivity_level: str
    backup_status: str
    network_segmentation: str
    cybersecurity_maturity_nist: Optional[int]
    # Informational fields only (Requirements brief: Incident Year, Estimated
    # Financial Loss, Incident Severity, Additional Notes) - captured for the
    # report and Assessment-page display, deliberately NOT read anywhere in
    # riqf.calculator or riqf.classifier. See tests/test_calculator.py's
    # purity test, which asserts varying these never changes the ImpactScore.
    incident_year: Optional[int] = None
    financial_loss_usd: Optional[float] = None
    incident_severity: Optional[str] = None
    additional_notes: Optional[str] = None


def validate_incident_input(
    organization: str,
    industry: Optional[str],
    downtime_hours: float,
    recovery_cost_usd: float,
    records_leaked: int,
    data_sensitivity_level: str,
    backup_status: str,
    network_segmentation: str,
    cybersecurity_maturity_nist: Optional[int] = None,
    incident_year: Optional[int] = None,
    financial_loss_usd: Optional[float] = None,
    incident_severity: Optional[str] = None,
    additional_notes: Optional[str] = None,
) -> IncidentInput:
    """Validate a single incident's inputs (from the Assessment form or a dataset
    row). Raises InputValidationError with a clear, user-facing message on failure."""

    if not organization or not organization.strip():
        raise InputValidationError("Organization / incident name is required.")

    if downtime_hours is None or downtime_hours < 0:
        raise InputValidationError("Downtime (hours) must be zero or a positive number.")

    if recovery_cost_usd is None or recovery_cost_usd < 0:
        raise InputValidationError("Recovery cost (USD) must be zero or a positive number.")

    if records_leaked is None or records_leaked < 0:
        raise InputValidationError("Records leaked must be zero or a positive integer.")

    if data_sensitivity_level not in VALID_SENSITIVITY_LEVELS:
        raise InputValidationError(
            f"Data sensitivity level must be one of {sorted(VALID_SENSITIVITY_LEVELS)}."
        )

    if backup_status not in VALID_BACKUP_STATUSES:
        raise InputValidationError(f"Backup status must be one of {sorted(VALID_BACKUP_STATUSES)}.")

    if network_segmentation not in VALID_SEGMENTATION_STATUSES:
        raise InputValidationError(
            f"Network segmentation must be one of {sorted(VALID_SEGMENTATION_STATUSES)}."
        )

    if cybersecurity_maturity_nist is not None and not (1 <= cybersecurity_maturity_nist <= 4):
        raise InputValidationError("NIST CSF maturity tier must be between 1 and 4.")

    if incident_year is not None:
        max_year = datetime.now().year + 1
        if not (MIN_INCIDENT_YEAR <= incident_year <= max_year):
            raise InputValidationError(
                f"Incident year must be between {MIN_INCIDENT_YEAR} and {max_year}."
            )

    if financial_loss_usd is not None and financial_loss_usd < 0:
        raise InputValidationError("Estimated financial loss (USD) must be zero or a positive number.")

    if incident_severity is not None and incident_severity not in VALID_SEVERITY_LEVELS:
        raise InputValidationError(
            f"Incident severity must be one of {sorted(VALID_SEVERITY_LEVELS)}."
        )

    return IncidentInput(
        organization=organization.strip(),
        industry=industry,
        downtime_hours=float(downtime_hours),
        recovery_cost_usd=float(recovery_cost_usd),
        records_leaked=int(records_leaked),
        data_sensitivity_level=data_sensitivity_level,
        backup_status=backup_status,
        network_segmentation=network_segmentation,
        cybersecurity_maturity_nist=cybersecurity_maturity_nist,
        incident_year=int(incident_year) if incident_year is not None else None,
        financial_loss_usd=float(financial_loss_usd) if financial_loss_usd is not None else None,
        incident_severity=incident_severity,
        additional_notes=additional_notes.strip() if additional_notes else None,
    )


def incident_input_from_row(row: pd.Series) -> IncidentInput:
    """Build an IncidentInput from a data_loader incidents.csv row (case-study
    mode) or a normalized uploaded-file row (see data_loader.load_uploaded_dataset).
    Every field beyond the required three (organization/downtime_hours/
    recovery_cost_usd) is read defensively with .get() + pd.notna(), since an
    uploaded file may be missing columns that the curated incidents.csv always has."""
    maturity = row.get("cybersecurity_maturity_nist")
    maturity = int(maturity) if pd.notna(maturity) else None
    records_leaked = row.get("records_leaked")
    records_leaked = int(records_leaked) if pd.notna(records_leaked) else 0

    year = row.get("year")
    year = int(year) if pd.notna(year) else None
    financial_loss = row.get("financial_loss_total_usd")
    financial_loss = float(financial_loss) if pd.notna(financial_loss) else None
    severity = row.get("incident_severity")
    severity = severity if pd.notna(severity) and severity else None
    notes = row.get("notes")
    notes = notes if pd.notna(notes) and notes else None

    return validate_incident_input(
        organization=row["organization"],
        industry=row.get("industry"),
        downtime_hours=row["downtime_hours"],
        recovery_cost_usd=row["recovery_cost_usd"],
        records_leaked=records_leaked,
        data_sensitivity_level=row.get("data_sensitivity_level", "None"),
        backup_status=row.get("backup_status", "Unknown"),
        network_segmentation=row.get("network_segmentation", "Unknown"),
        cybersecurity_maturity_nist=maturity,
        incident_year=year,
        financial_loss_usd=financial_loss,
        incident_severity=severity,
        additional_notes=notes,
    )


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Deduplicate and coerce types on a raw incidents dataframe. Used by
    scripts/build_dataset.py when assembling/refreshing incidents.csv."""
    cleaned = df.drop_duplicates(subset="incident_id").copy()
    cleaned = cleaned.sort_values("incident_id").reset_index(drop=True)
    return cleaned
