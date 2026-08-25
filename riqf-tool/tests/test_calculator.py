import math

import pytest

from riqf.config import load_weights
from riqf.data_processor import validate_incident_input
from riqf.calculator import calculate_riqf, compute_leakage_component


@pytest.fixture(scope="module")
def weights():
    return load_weights()


def test_jbs_known_case_hand_computed(weights):
    """JBS Foods: downtime=72h, alpha(Food & Agriculture)=7,420,000, RC=11,000,000,
    no leakage. Hand-computed expected ImpactScore."""
    incident = validate_incident_input(
        organization="JBS Foods",
        industry="Food & Agriculture",
        downtime_hours=72,
        recovery_cost_usd=11_000_000,
        records_leaked=0,
        data_sensitivity_level="None",
        backup_status="Full",
        network_segmentation="No",
        cybersecurity_maturity_nist=1,
    )
    result = calculate_riqf(incident, weights)

    expected_ttr = 72 * 7_420_000
    expected_impact = expected_ttr + 0 + 11_000_000

    assert result.ttr_component == pytest.approx(expected_ttr)
    assert result.leakage_component == 0.0
    assert result.recovery_cost == 11_000_000
    assert result.impact_score == pytest.approx(expected_impact)


def test_breakdown_sums_to_total(weights):
    """Component breakdown must always sum to the total ImpactScore, for any inputs."""
    incident = validate_incident_input(
        organization="Test Co",
        industry="Healthcare",
        downtime_hours=500,
        recovery_cost_usd=2_000_000,
        records_leaked=50_000,
        data_sensitivity_level="High",
        backup_status="Partial",
        network_segmentation="Partial",
        cybersecurity_maturity_nist=2,
    )
    result = calculate_riqf(incident, weights)

    total = result.ttr_component + result.leakage_component + result.recovery_cost
    assert result.impact_score == pytest.approx(total)

    pct_total = result.ttr_pct + result.leakage_pct + result.recovery_cost_pct
    assert pct_total == pytest.approx(100.0, abs=0.1)


def test_zero_downtime_and_zero_leakage(weights):
    """Edge case: zero downtime and zero records leaked -> ImpactScore == recovery cost only."""
    incident = validate_incident_input(
        organization="Zero Case",
        industry=None,
        downtime_hours=0,
        recovery_cost_usd=500_000,
        records_leaked=0,
        data_sensitivity_level="None",
        backup_status="Unknown",
        network_segmentation="Unknown",
    )
    result = calculate_riqf(incident, weights)

    assert result.ttr_component == 0.0
    assert result.leakage_component == 0.0
    assert result.impact_score == pytest.approx(500_000)


def test_unknown_industry_falls_back_to_global_default(weights):
    """An industry not present in weights.yaml's by_industry map should fall back
    to the global default alpha, not error."""
    incident = validate_incident_input(
        organization="Unmapped Industry Co",
        industry="Some Industry Not In Config",
        downtime_hours=10,
        recovery_cost_usd=100_000,
        records_leaked=0,
        data_sensitivity_level="None",
        backup_status="Unknown",
        network_segmentation="Unknown",
    )
    result = calculate_riqf(incident, weights)

    assert result.alpha_used == weights.global_default_alpha_usd_per_hour
    assert result.ttr_component == pytest.approx(10 * weights.global_default_alpha_usd_per_hour)


def test_energy_industry_uses_sourced_alpha(weights):
    """Energy industry now has a sourced alpha ($148,400/hr from Colonial Pipeline's
    2020 annual revenue / 8760 hours) rather than falling back to the global default."""
    incident = validate_incident_input(
        organization="Colonial Pipeline",
        industry="Energy",
        downtime_hours=144,
        recovery_cost_usd=4_400_000,
        records_leaked=0,
        data_sensitivity_level="None",
        backup_status="Unknown",
        network_segmentation="Partial",
    )
    result = calculate_riqf(incident, weights)

    # Energy alpha = $148,400/hr (sourced from Colonial Pipeline's $1.3B annual revenue)
    assert result.alpha_used == pytest.approx(148_400)
    assert result.ttr_component == pytest.approx(144 * 148_400)


def test_alpha_and_beta_overrides_are_respected(weights):
    incident = validate_incident_input(
        organization="Override Co",
        industry="Food & Agriculture",
        downtime_hours=10,
        recovery_cost_usd=0,
        records_leaked=100,
        data_sensitivity_level="Low",
        backup_status="Unknown",
        network_segmentation="Unknown",
    )
    result = calculate_riqf(incident, weights, alpha_override=1000.0, beta_override=5.0)

    assert result.alpha_used == 1000.0
    assert result.beta_used == 5.0
    assert result.ttr_component == pytest.approx(10 * 1000.0)


def test_leakage_scaling_sqrt_damping_matches_manual_calc(weights):
    """sensitivity_weighted method: sqrt(records) x beta x sensitivity_multiplier."""
    beta = weights.get_beta()
    multiplier = weights.get_sensitivity_multiplier("Critical")

    leakage = compute_leakage_component(
        records_leaked=190_000_000,
        data_sensitivity_level="Critical",
        beta=beta,
        weights=weights,
    )
    expected = math.sqrt(190_000_000) * beta * multiplier
    assert leakage == pytest.approx(expected)

    # And critically: sqrt-damped leakage must stay well below a naive linear
    # (records x beta) calculation for a mega-breach, which is the whole point.
    naive_linear = 190_000_000 * beta
    assert leakage < naive_linear / 100


def test_leakage_zero_when_no_records_leaked(weights):
    beta = weights.get_beta()
    leakage = compute_leakage_component(0, "None", beta, weights)
    assert leakage == 0.0


def test_informational_fields_do_not_affect_impact_score(weights):
    """Purity guarantee: incident_year / financial_loss_usd / incident_severity /
    additional_notes are report-only (Requirements brief additions) and must never
    change ttr_component / leakage_component / recovery_cost / impact_score."""
    base_kwargs = dict(
        organization="Purity Co",
        industry="Manufacturing",
        downtime_hours=200,
        recovery_cost_usd=3_000_000,
        records_leaked=1000,
        data_sensitivity_level="Medium",
        backup_status="Partial",
        network_segmentation="Partial",
        cybersecurity_maturity_nist=2,
    )

    baseline = validate_incident_input(**base_kwargs)
    baseline_result = calculate_riqf(baseline, weights)

    with_extras = validate_incident_input(
        **base_kwargs,
        incident_year=2024,
        financial_loss_usd=999_000_000,
        incident_severity="Critical",
        additional_notes="This should have zero effect on the score.",
    )
    extras_result = calculate_riqf(with_extras, weights)

    assert extras_result.ttr_component == pytest.approx(baseline_result.ttr_component)
    assert extras_result.leakage_component == pytest.approx(baseline_result.leakage_component)
    assert extras_result.recovery_cost == pytest.approx(baseline_result.recovery_cost)
    assert extras_result.impact_score == pytest.approx(baseline_result.impact_score)

    # And the fields ARE carried through onto the result for reporting purposes.
    assert extras_result.incident_year == 2024
    assert extras_result.financial_loss_usd == 999_000_000
    assert extras_result.incident_severity == "Critical"
    assert extras_result.additional_notes == "This should have zero effect on the score."
