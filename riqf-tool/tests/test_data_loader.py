import io

import pandas as pd
import pytest

from riqf.data_loader import (
    REQUIRED_COLUMNS,
    DatasetValidationError,
    UploadValidationError,
    get_incident,
    list_case_studies,
    load_incidents,
    load_sources,
    load_uploaded_dataset,
    resolve_citations,
)


@pytest.fixture(scope="module")
def incidents_df():
    return load_incidents()


def test_incidents_has_expected_columns(incidents_df):
    for col in REQUIRED_COLUMNS:
        assert col in incidents_df.columns


def test_incidents_has_at_least_seven_case_studies(incidents_df):
    assert len(incidents_df) >= 7


def test_incidents_source_citation_key_never_blank(incidents_df):
    assert not incidents_df["source_citation_key"].isna().any()
    assert not (incidents_df["source_citation_key"] == "").any()


def test_incidents_no_duplicate_ids(incidents_df):
    assert not incidents_df["incident_id"].duplicated().any()


def test_jbs_foods_present(incidents_df):
    assert "JBS Foods" in incidents_df["organization"].values


def test_load_incidents_rejects_missing_columns(tmp_path):
    bad_csv = tmp_path / "bad_incidents.csv"
    bad_csv.write_text("incident_id,organization\n1,Foo\n", encoding="utf-8")
    with pytest.raises(DatasetValidationError):
        load_incidents(bad_csv)


def test_load_incidents_rejects_missing_citation_key(tmp_path):
    cols = ",".join(REQUIRED_COLUMNS)
    row_values = []
    for col in REQUIRED_COLUMNS:
        if col == "incident_id":
            row_values.append("1")
        elif col == "source_citation_key":
            row_values.append("")
        elif col in ("organization", "industry", "country_region", "ransomware_family",
                      "data_sensitivity_level", "backup_status", "network_segmentation",
                      "data_confidence", "last_verified_date", "notes"):
            row_values.append("x")
        else:
            row_values.append("1")
    bad_csv = tmp_path / "bad_incidents.csv"
    bad_csv.write_text(cols + "\n" + ",".join(row_values) + "\n", encoding="utf-8")
    with pytest.raises(DatasetValidationError):
        load_incidents(bad_csv)


def test_load_sources_has_expected_columns():
    sources_df = load_sources()
    for col in ["citation_key", "full_harvard_reference", "url", "publisher_type", "accessed_date"]:
        assert col in sources_df.columns


def test_list_case_studies_returns_organization_names(incidents_df):
    names = list_case_studies(incidents_df)
    assert "JBS Foods" in names
    assert len(names) == len(incidents_df)


def test_get_incident_returns_row(incidents_df):
    row = get_incident("JBS Foods", incidents_df)
    assert row["industry"] == "Food & Agriculture"


def test_get_incident_raises_for_unknown_org(incidents_df):
    with pytest.raises(KeyError):
        get_incident("Nonexistent Corp", incidents_df)


def test_resolve_citations_expands_pipe_separated_keys():
    sources_df = load_sources()
    resolved = resolve_citations("MSSPAlert2021|WikipediaJBS2021", sources_df)
    assert len(resolved) == 2
    assert all(r["reference"] is not None for r in resolved)


def _csv_buffer(text: str, name: str = "upload.csv") -> io.BytesIO:
    buf = io.BytesIO(text.encode("utf-8"))
    buf.name = name  # type: ignore[attr-defined]
    return buf


def test_load_uploaded_dataset_normalizes_alias_columns():
    csv_text = (
        "Company Name,Sector,Downtime (Hours),Recovery Cost,Backup Readiness\n"
        "Acme Corp,Manufacturing,48,1000000,Full\n"
    )
    df = load_uploaded_dataset(_csv_buffer(csv_text))
    assert "organization" in df.columns
    assert "industry" in df.columns
    assert "downtime_hours" in df.columns
    assert "recovery_cost_usd" in df.columns
    assert "backup_status" in df.columns
    assert df.iloc[0]["organization"] == "Acme Corp"
    assert df.iloc[0]["downtime_hours"] == 48


def test_load_uploaded_dataset_rejects_missing_required_column():
    csv_text = "organization,industry\nAcme Corp,Manufacturing\n"
    with pytest.raises(UploadValidationError):
        load_uploaded_dataset(_csv_buffer(csv_text))


def test_load_uploaded_dataset_rejects_unsupported_extension():
    with pytest.raises(UploadValidationError):
        load_uploaded_dataset(_csv_buffer("a,b\n1,2\n", name="upload.txt"))


def test_load_uploaded_dataset_rejects_blank_required_value():
    csv_text = "organization,downtime_hours,recovery_cost_usd\n,48,1000000\n"
    with pytest.raises(UploadValidationError):
        load_uploaded_dataset(_csv_buffer(csv_text))


def test_load_uploaded_dataset_rejects_empty_file():
    csv_text = "organization,downtime_hours,recovery_cost_usd\n"
    with pytest.raises(UploadValidationError):
        load_uploaded_dataset(_csv_buffer(csv_text))


def test_load_uploaded_dataset_accepts_xlsx():
    """The Assessment page advertises .xlsx upload support (file_uploader types
    and the page caption), so the Excel read path must actually work — this
    regresses a real deployment bug where openpyxl was missing from
    requirements.txt and every .xlsx upload failed at runtime."""
    pytest.importorskip("openpyxl")

    df_in = pd.DataFrame(
        {
            "Organization": ["Excel Corp"],
            "Downtime (Hours)": [72],
            "Recovery Cost (USD)": [1_500_000],
        }
    )
    buf = io.BytesIO()
    df_in.to_excel(buf, index=False, engine="openpyxl")
    buf.seek(0)
    buf.name = "upload.xlsx"  # type: ignore[attr-defined]

    df = load_uploaded_dataset(buf)
    assert list(df["organization"]) == ["Excel Corp"]
    assert list(df["downtime_hours"]) == [72]
    assert list(df["recovery_cost_usd"]) == [1_500_000]
