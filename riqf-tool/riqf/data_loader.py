"""Data Loading Module.

Reads and validates data/processed/incidents.csv and data/sources.csv. Raises on
schema problems rather than silently continuing, since a malformed dataset would
otherwise produce silently wrong RIQF scores.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import pandas as pd

from riqf.config import DEFAULT_INCIDENTS_PATH, DEFAULT_SOURCES_PATH

REQUIRED_COLUMNS = [
    "incident_id",
    "organization",
    "industry",
    "year",
    "country_region",
    "ransomware_family",
    "downtime_hours",
    "recovery_time_days",
    "recovery_cost_usd",
    "ransom_paid_usd",
    "financial_loss_total_usd",
    "records_leaked",
    "data_sensitivity_level",
    "backup_status",
    "network_segmentation",
    "cybersecurity_maturity_nist",
    "data_confidence",
    "source_citation_key",
    "last_verified_date",
    "notes",
]

NUMERIC_COLUMNS = [
    "downtime_hours",
    "recovery_time_days",
    "recovery_cost_usd",
    "ransom_paid_usd",
    "financial_loss_total_usd",
    "records_leaked",
    "cybersecurity_maturity_nist",
]

NON_NEGATIVE_COLUMNS = [
    "downtime_hours",
    "recovery_time_days",
    "recovery_cost_usd",
    "ransom_paid_usd",
    "financial_loss_total_usd",
    "records_leaked",
]


class DatasetValidationError(ValueError):
    """Raised when incidents.csv fails schema or integrity checks."""


class UploadValidationError(ValueError):
    """Raised when a user-uploaded incident file (Assessment page, "Upload incident
    file" mode) can't be read or is missing a required column."""


# Deliberately more lenient than REQUIRED_COLUMNS above (which governs the curated
# data/processed/incidents.csv): only these three are needed to run a RIQF
# assessment at all. Everything else is defaulted by incident_input_from_row().
UPLOAD_REQUIRED_COLUMNS = ["organization", "downtime_hours", "recovery_cost_usd"]

# Normalized-header (see _normalize_header) -> canonical column name, so an
# uploaded CSV/Excel file doesn't have to match data/processed/incidents.csv's
# exact schema. Canonical names are the ones incident_input_from_row() /
# validate_incident_input() already expect.
UPLOAD_COLUMN_ALIASES = {
    "organization": "organization",
    "organisation": "organization",
    "org_name": "organization",
    "company": "organization",
    "company_name": "organization",
    "incident_organization": "organization",
    "industry": "industry",
    "sector": "industry",
    "industry_sector": "industry",
    "year": "year",
    "incident_year": "year",
    "downtime_hours": "downtime_hours",
    "downtime": "downtime_hours",
    "downtime_hrs": "downtime_hours",
    "downtime_hours_or_days": "downtime_hours",
    "recovery_cost_usd": "recovery_cost_usd",
    "recovery_cost": "recovery_cost_usd",
    "financial_loss_total_usd": "financial_loss_total_usd",
    "financial_loss": "financial_loss_total_usd",
    "estimated_financial_loss": "financial_loss_total_usd",
    "financial_loss_usd": "financial_loss_total_usd",
    "records_leaked": "records_leaked",
    "records": "records_leaked",
    "records_exposed": "records_leaked",
    "data_exfiltration_impact": "records_leaked",
    "data_sensitivity_level": "data_sensitivity_level",
    "data_sensitivity": "data_sensitivity_level",
    "sensitivity": "data_sensitivity_level",
    "backup_status": "backup_status",
    "backup_readiness": "backup_status",
    "backup": "backup_status",
    "network_segmentation": "network_segmentation",
    "network_segmentation_level": "network_segmentation",
    "segmentation": "network_segmentation",
    "cybersecurity_maturity_nist": "cybersecurity_maturity_nist",
    "cybersecurity_maturity_level": "cybersecurity_maturity_nist",
    "cybersecurity_maturity": "cybersecurity_maturity_nist",
    "nist_tier": "cybersecurity_maturity_nist",
    "nist_csf_tier": "cybersecurity_maturity_nist",
    "maturity": "cybersecurity_maturity_nist",
    "incident_severity": "incident_severity",
    "severity": "incident_severity",
    "notes": "notes",
    "additional_notes": "notes",
    "comments": "notes",
}


def _normalize_header(col) -> str:
    """'Estimated Financial Loss', 'Downtime (Hours)', ' Backup-Status ' all
    normalize to a single lookup key in UPLOAD_COLUMN_ALIASES."""
    s = str(col).strip().lower()
    s = re.sub(r"[^\w]+", "_", s)
    return re.sub(r"_+", "_", s).strip("_")


def load_uploaded_dataset(uploaded_file, filename: Optional[str] = None) -> pd.DataFrame:
    """Read a user-uploaded incident file (Assessment page "Upload incident file"
    mode) from a Streamlit UploadedFile, a plain file object, or a file-like buffer.
    Deliberately lenient compared to load_incidents(): only organization/
    downtime_hours/recovery_cost_usd are required, every other recognized column
    is renamed onto the canonical schema and anything unrecognized is left as-is
    (and simply unused downstream). Raises UploadValidationError on an unsupported
    extension, an empty file, or a missing required column."""
    name = filename or getattr(uploaded_file, "name", "")
    suffix = Path(name).suffix.lower()

    try:
        if suffix == ".csv":
            df = pd.read_csv(uploaded_file)
        elif suffix in (".xlsx", ".xls"):
            df = pd.read_excel(uploaded_file)
        else:
            raise UploadValidationError(
                f"Unsupported file type '{suffix or name}'. Please upload a .csv, .xlsx, or .xls file."
            )
    except UploadValidationError:
        raise
    except Exception as exc:  # pandas raises a variety of parser-specific errors
        raise UploadValidationError(f"Could not read '{name}': {exc}") from exc

    if df.empty:
        raise UploadValidationError(f"'{name}' has no data rows.")

    rename_map = {}
    for col in df.columns:
        canonical = UPLOAD_COLUMN_ALIASES.get(_normalize_header(col))
        if canonical:
            rename_map[col] = canonical
    df = df.rename(columns=rename_map)

    missing = [c for c in UPLOAD_REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise UploadValidationError(
            f"'{name}' is missing required column(s): {missing}. "
            "See data/sample_upload_template.csv for the expected format."
        )

    # Coerce numeric columns so a blank/non-numeric cell becomes a detectable NaN
    # rather than silently flowing into validate_incident_input() as a string
    # (which would crash) or being skipped by a `< 0` comparison (NaN < 0 is
    # False, so a blank required field would otherwise pass validation silently).
    numeric_cols = [
        "year", "downtime_hours", "recovery_cost_usd", "financial_loss_total_usd",
        "records_leaked", "cybersecurity_maturity_nist",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df["organization"] = df["organization"].apply(lambda v: str(v).strip() if pd.notna(v) else "")

    bad_mask = (
        (df["organization"] == "")
        | df["downtime_hours"].isna()
        | df["recovery_cost_usd"].isna()
    )
    if bad_mask.any():
        bad_rows = (df.index[bad_mask] + 1).tolist()
        raise UploadValidationError(
            f"'{name}' row(s) {bad_rows} are missing a required value "
            "(organization, downtime_hours, or recovery_cost_usd)."
        )

    return df


def load_incidents(path: Path = DEFAULT_INCIDENTS_PATH) -> pd.DataFrame:
    """Load, validate, and return the case-study incidents dataset."""
    # keep_default_na=False: pandas' default NA sentinel list includes the literal
    # string "None", which would otherwise silently turn a legitimate
    # data_sensitivity_level="None" (meaning "no data was leaked") into NaN. Blank
    # numeric cells are still coerced to NaN explicitly below via pd.to_numeric.
    df = pd.read_csv(path, keep_default_na=False, na_values=[""])

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DatasetValidationError(f"incidents.csv is missing required columns: {missing}")

    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if df["source_citation_key"].isna().any() or (df["source_citation_key"] == "").any():
        bad_rows = df.loc[
            df["source_citation_key"].isna() | (df["source_citation_key"] == ""),
            "organization",
        ].tolist()
        raise DatasetValidationError(
            f"Every row must have a source_citation_key. Rows missing one: {bad_rows}"
        )

    for col in NON_NEGATIVE_COLUMNS:
        negative = df[df[col] < 0]
        if not negative.empty:
            raise DatasetValidationError(
                f"Column '{col}' has negative values for: {negative['organization'].tolist()}"
            )

    if df["incident_id"].duplicated().any():
        raise DatasetValidationError("incidents.csv has duplicate incident_id values")

    return df


def load_sources(path: Path = DEFAULT_SOURCES_PATH) -> pd.DataFrame:
    """Load the citation-key -> reference lookup table."""
    df = pd.read_csv(path)
    required = ["citation_key", "full_harvard_reference", "url", "publisher_type", "accessed_date"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise DatasetValidationError(f"sources.csv is missing required columns: {missing}")
    return df


def list_case_studies(df: pd.DataFrame | None = None) -> list[str]:
    """Return organization names in incident_id order, for dropdown population."""
    if df is None:
        df = load_incidents()
    return df.sort_values("incident_id")["organization"].tolist()


def get_incident(organization: str, df: pd.DataFrame | None = None) -> pd.Series:
    """Return a single incident row by organization name."""
    if df is None:
        df = load_incidents()
    matches = df[df["organization"] == organization]
    if matches.empty:
        raise KeyError(f"No incident found for organization: {organization!r}")
    return matches.iloc[0]


def resolve_citations(citation_key_field: str, sources_df: pd.DataFrame) -> list[dict]:
    """Expand a pipe-separated source_citation_key string into full reference dicts."""
    keys = [k.strip() for k in citation_key_field.split("|") if k.strip()]
    lookup = sources_df.set_index("citation_key")
    results = []
    for key in keys:
        if key in lookup.index:
            row = lookup.loc[key]
            results.append(
                {
                    "citation_key": key,
                    "reference": row["full_harvard_reference"],
                    "url": row["url"],
                }
            )
        else:
            results.append({"citation_key": key, "reference": None, "url": None})
    return results
