import pandas as pd
import pytest

from riqf.data_processor import (
    InputValidationError,
    clean_dataframe,
    incident_input_from_row,
    validate_incident_input,
)


def _valid_kwargs(**overrides):
    kwargs = dict(
        organization="Test Org",
        industry="Manufacturing",
        downtime_hours=100,
        recovery_cost_usd=1_000_000,
        records_leaked=0,
        data_sensitivity_level="None",
        backup_status="Full",
        network_segmentation="Yes",
        cybersecurity_maturity_nist=3,
    )
    kwargs.update(overrides)
    return kwargs


def test_valid_input_passes():
    result = validate_incident_input(**_valid_kwargs())
    assert result.organization == "Test Org"


def test_blank_organization_rejected():
    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(organization="   "))


def test_negative_downtime_rejected():
    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(downtime_hours=-1))


def test_negative_recovery_cost_rejected():
    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(recovery_cost_usd=-1))


def test_negative_records_leaked_rejected():
    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(records_leaked=-5))


def test_invalid_sensitivity_level_rejected():
    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(data_sensitivity_level="Extreme"))


def test_invalid_backup_status_rejected():
    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(backup_status="Maybe"))


def test_invalid_segmentation_rejected():
    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(network_segmentation="Sometimes"))


def test_maturity_out_of_range_rejected():
    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(cybersecurity_maturity_nist=5))


def test_maturity_none_is_allowed():
    result = validate_incident_input(**_valid_kwargs(cybersecurity_maturity_nist=None))
    assert result.cybersecurity_maturity_nist is None


def test_incident_input_from_row_handles_nan_fields():
    row = pd.Series(
        {
            "organization": "NaN Test Co",
            "industry": "Energy",
            "downtime_hours": 50,
            "recovery_cost_usd": 200_000,
            "records_leaked": float("nan"),
            "data_sensitivity_level": "None",
            "backup_status": "Unknown",
            "network_segmentation": "Unknown",
            "cybersecurity_maturity_nist": float("nan"),
        }
    )
    incident = incident_input_from_row(row)
    assert incident.records_leaked == 0
    assert incident.cybersecurity_maturity_nist is None


def test_incident_year_out_of_range_rejected():
    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(incident_year=1800))


def test_incident_year_too_far_future_rejected():
    from datetime import datetime

    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(incident_year=datetime.now().year + 10))


def test_negative_financial_loss_rejected():
    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(financial_loss_usd=-1))


def test_invalid_incident_severity_rejected():
    with pytest.raises(InputValidationError):
        validate_incident_input(**_valid_kwargs(incident_severity="Catastrophic"))


def test_optional_fields_default_to_none():
    result = validate_incident_input(**_valid_kwargs())
    assert result.incident_year is None
    assert result.financial_loss_usd is None
    assert result.incident_severity is None
    assert result.additional_notes is None


def test_optional_fields_are_accepted_and_stored():
    result = validate_incident_input(
        **_valid_kwargs(
            incident_year=2024,
            financial_loss_usd=5_000_000,
            incident_severity="High",
            additional_notes="  some context  ",
        )
    )
    assert result.incident_year == 2024
    assert result.financial_loss_usd == 5_000_000
    assert result.incident_severity == "High"
    assert result.additional_notes == "some context"


def test_incident_input_from_row_picks_up_optional_fields():
    row = pd.Series(
        {
            "organization": "Full Row Co",
            "industry": "Energy",
            "year": 2022,
            "downtime_hours": 10,
            "recovery_cost_usd": 100_000,
            "financial_loss_total_usd": 2_000_000,
            "records_leaked": 0,
            "data_sensitivity_level": "None",
            "backup_status": "Unknown",
            "network_segmentation": "Unknown",
            "notes": "Some case-study note",
        }
    )
    incident = incident_input_from_row(row)
    assert incident.incident_year == 2022
    assert incident.financial_loss_usd == 2_000_000
    assert incident.additional_notes == "Some case-study note"
    # incidents.csv has no incident_severity column - must default to None, not error.
    assert incident.incident_severity is None


def test_clean_dataframe_deduplicates_and_sorts():
    df = pd.DataFrame(
        {
            "incident_id": [3, 1, 2, 1],
            "organization": ["C", "A", "B", "A-dup"],
        }
    )
    cleaned = clean_dataframe(df)
    assert cleaned["incident_id"].tolist() == [1, 2, 3]
    assert len(cleaned) == 3
