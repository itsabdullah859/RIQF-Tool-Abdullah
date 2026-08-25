"""Tests for riqf.config — config loading, validation, and resolution logic."""

import pytest

from riqf.config import (
    WeightsConfig,
    RiskThresholdsConfig,
    load_weights,
    load_risk_thresholds,
)


@pytest.fixture(scope="module")
def weights():
    return load_weights()


@pytest.fixture(scope="module")
def risk_config():
    return load_risk_thresholds()


class TestWeightsConfig:
    def test_loads_without_error(self, weights):
        assert isinstance(weights, WeightsConfig)

    def test_global_default_alpha_is_positive(self, weights):
        assert weights.global_default_alpha_usd_per_hour > 0

    def test_beta_is_positive(self, weights):
        assert weights.beta_default_usd_per_record > 0

    def test_alpha_by_industry_has_entries(self, weights):
        assert len(weights.alpha_by_industry) > 0

    def test_food_agriculture_alpha_is_sourced(self, weights):
        entry = weights.alpha_by_industry["Food & Agriculture"]
        assert entry.value_usd_per_hour is not None
        assert entry.value_usd_per_hour > 0
        assert entry.source_citation_key is not None

    def test_energy_alpha_is_sourced(self, weights):
        """Energy alpha was previously TODO_RESEARCH (null); now sourced at $148,400/hr."""
        entry = weights.alpha_by_industry["Energy"]
        assert entry.value_usd_per_hour is not None
        assert entry.value_usd_per_hour == pytest.approx(148_400)
        assert entry.source_citation_key == "INLCyOTEColonial2021"

    def test_hospitality_gaming_alpha_is_sourced(self, weights):
        entry = weights.alpha_by_industry["Hospitality-Gaming"]
        assert entry.value_usd_per_hour is not None
        assert entry.value_usd_per_hour == pytest.approx(350_000)

    def test_manufacturing_alpha_is_null_double_counting(self, weights):
        entry = weights.alpha_by_industry["Manufacturing"]
        assert entry.value_usd_per_hour is None
        assert "double_counting" in entry.derivation_method

    def test_healthcare_alpha_is_null_double_counting(self, weights):
        entry = weights.alpha_by_industry["Healthcare"]
        assert entry.value_usd_per_hour is None
        assert "double_counting" in entry.derivation_method

    def test_automotive_alpha_is_null_double_counting(self, weights):
        entry = weights.alpha_by_industry["Automotive-IT Services"]
        assert entry.value_usd_per_hour is None
        assert "double_counting" in entry.derivation_method

    def test_get_alpha_with_override(self, weights):
        result = weights.get_alpha("Food & Agriculture", override=999.0)
        assert result == 999.0

    def test_get_alpha_industry_specific(self, weights):
        result = weights.get_alpha("Food & Agriculture")
        assert result == pytest.approx(7_420_000)

    def test_get_alpha_unknown_industry_falls_back(self, weights):
        result = weights.get_alpha("Nonexistent Industry")
        assert result == weights.global_default_alpha_usd_per_hour

    def test_get_alpha_none_industry_falls_back(self, weights):
        result = weights.get_alpha(None)
        assert result == weights.global_default_alpha_usd_per_hour

    def test_get_beta_with_override(self, weights):
        result = weights.get_beta(override=42.0)
        assert result == 42.0

    def test_get_beta_default(self, weights):
        result = weights.get_beta()
        assert result == pytest.approx(150)

    def test_get_sensitivity_multiplier_none(self, weights):
        assert weights.get_sensitivity_multiplier("None") == 0.0

    def test_get_sensitivity_multiplier_low(self, weights):
        assert weights.get_sensitivity_multiplier("Low") == 0.5

    def test_get_sensitivity_multiplier_critical(self, weights):
        assert weights.get_sensitivity_multiplier("Critical") == 2.0

    def test_get_sensitivity_multiplier_unknown_returns_zero(self, weights):
        assert weights.get_sensitivity_multiplier("SomethingWeird") == 0.0

    def test_get_sensitivity_multiplier_empty_returns_zero(self, weights):
        assert weights.get_sensitivity_multiplier("") == 0.0

    def test_leakage_method_is_sensitivity_weighted(self, weights):
        assert weights.leakage_method == "sensitivity_weighted"

    def test_all_derivation_notes_are_nonempty(self, weights):
        assert weights.global_default_derivation_note.strip()
        assert weights.beta_derivation_note.strip()
        assert weights.leakage_justification_note.strip()
        for industry, entry in weights.alpha_by_industry.items():
            assert entry.derivation_note.strip(), f"{industry} missing derivation_note"


class TestRiskThresholdsConfig:
    def test_loads_without_error(self, risk_config):
        assert isinstance(risk_config, RiskThresholdsConfig)

    def test_default_method_is_normalized(self, risk_config):
        assert risk_config.default_method == "normalized"

    def test_normalized_log_scale_is_true(self, risk_config):
        assert risk_config.normalized_log_scale is True

    def test_reference_range_min_less_than_max(self, risk_config):
        assert risk_config.normalized_range_min_usd < risk_config.normalized_range_max_usd

    def test_has_four_bands(self, risk_config):
        assert len(risk_config.normalized_bands) == 4

    def test_bands_are_sorted(self, risk_config):
        scores = [b.max_score for b in risk_config.normalized_bands]
        assert scores == sorted(scores)

    def test_band_labels_are_correct(self, risk_config):
        labels = [b.label for b in risk_config.normalized_bands]
        assert labels == ["Low", "Medium", "High", "Critical"]

    def test_band_max_scores_are_25_50_75_100(self, risk_config):
        scores = [b.max_score for b in risk_config.normalized_bands]
        assert scores == [25, 50, 75, 100]

    def test_derivation_notes_are_nonempty(self, risk_config):
        assert risk_config.normalized_derivation_note.strip()
        assert risk_config.quartile_derivation_note.strip()
