"""Phase 9 Comprehensive Scientific Validation & Benchmark Hardening Test Suite."""
import math
import numpy as np
import pandas as pd
import pytest

from backend.app.generators.mixed_type_engine import (
    cramers_v,
    correlation_ratio,
    compute_mixed_association_matrix,
    MixedTypePreservationEngine,
)
from backend.app.generators.reference_generator import ReferenceBasedGenerator
from backend.app.validators.independent_validator import IndependentValidator
from backend.app.plugins.orbital_plugin import OrbitalDebrisDomainPlugin
from backend.app.feedback.improvement_loop import GenerationImprovementLoop


@pytest.fixture
def orbital_catalog_fixture():
    # Deterministic 150-record orbital catalog
    rng = np.random.default_rng(42)
    alt = np.linspace(350, 1400, 150)
    R_EARTH = 6378.137
    MU = 398600.4418
    a_km = R_EARTH + alt
    t_min = (2 * math.pi * np.sqrt(a_km ** 3 / MU)) / 60.0
    inc = np.linspace(15, 120, 150)
    ecc = np.clip(rng.beta(2, 20, size=150) * 0.2, 0.001, 0.15)
    rcs = np.full(150, 25.0)
    
    # Strongly coupled categorical: LEO vs MEO
    categories = []
    for h in alt:
        if h < 600:
            categories.append("Low (<10^-5)")
        elif h < 1000:
            categories.append("Moderate (10^-5 to 10^-3)")
        else:
            categories.append("Critical (>10^-3)")
            
    obj_types = rng.choice(["Debris", "Rocket Body", "Payload", "Unknown"], size=150)
    
    df = pd.DataFrame({
        "object_id": [f"DEB-{10000 + i}" for i in range(150)],
        "object_type": obj_types,
        "altitude_km": alt,
        "inclination_deg": inc,
        "eccentricity": ecc,
        "radar_cross_section_m2": rcs,
        "collision_risk_category": categories,
        "semi_major_axis_km": a_km,
        "orbital_period_min": t_min,
    })
    return df


# =============================================================================
# 1. Mixed-Type Dependency Metrics & Engine Tests
# =============================================================================
def test_cramers_v_bounds_and_contingency():
    s1 = pd.Series(["A", "A", "B", "B", "C", "C"] * 10)
    s2 = pd.Series(["X", "X", "Y", "Y", "Z", "Z"] * 10)
    # Perfect association -> Cramér's V should be ~1.0
    v_perf = cramers_v(s1, s2)
    assert 0.95 <= v_perf <= 1.0

    # Independent uniform categories
    rng = np.random.default_rng(123)
    s_rand1 = pd.Series(rng.choice(["A", "B", "C"], size=200))
    s_rand2 = pd.Series(rng.choice(["X", "Y", "Z"], size=200))
    v_indep = cramers_v(s_rand1, s_rand2)
    assert v_indep < 0.20


def test_correlation_ratio_bounds_and_eta():
    cat = pd.Series(["LEO"] * 50 + ["GEO"] * 50)
    num = pd.Series([500.0] * 50 + [35786.0] * 50)
    eta = correlation_ratio(cat, num)
    assert 0.99 <= eta <= 1.0

    # Constant numeric -> 0.0
    num_const = pd.Series([100.0] * 100)
    eta_const = correlation_ratio(cat, num_const)
    assert eta_const == 0.0


def test_compute_mixed_association_matrix(orbital_catalog_fixture):
    matrix, types = compute_mixed_association_matrix(orbital_catalog_fixture)
    assert matrix.shape[0] == matrix.shape[1]
    assert np.allclose(np.diag(matrix), 1.0)
    assert types["altitude_km"] == "numeric"
    assert types["collision_risk_category"] == "categorical"
    # Strong correlation ratio between altitude and collision risk
    eta = matrix.loc["collision_risk_category", "altitude_km"]
    assert eta >= 0.70


def test_mixed_type_preservation_engine_generation(orbital_catalog_fixture):
    engine = MixedTypePreservationEngine(random_state=42)
    synth_df = engine.fit_and_generate(
        reference_df=orbital_catalog_fixture,
        target_rows=300,
        laplace_smoothing_alpha=1.0,
        jitter_ratio=0.015,
    )
    assert len(synth_df) == 300
    assert set(synth_df.columns) == set(orbital_catalog_fixture.columns)
    
    # Check that collision_risk_category preserves altitude differences
    leo_alt = synth_df[synth_df["collision_risk_category"] == "Low (<10^-5)"]["altitude_km"].mean()
    crit_alt = synth_df[synth_df["collision_risk_category"] == "Critical (>10^-3)"]["altitude_km"].mean()
    assert crit_alt > leo_alt + 300  # Critical altitude must be significantly higher than LEO


# =============================================================================
# 2. Advanced Statistical Distribution Validator Tests
# =============================================================================
def test_layer2_advanced_statistical_metrics(orbital_catalog_fixture):
    gen = ReferenceBasedGenerator(seed=42)
    synth_df = gen.generate_from_reference(orbital_catalog_fixture, 300, enforce_physics=True)

    validator = IndependentValidator(random_state=42)
    rep = validator.validate(synth_df, orbital_catalog_fixture, domain="orbital_debris")
    l2 = rep["layer2_statistical"]

    assert l2["score"] >= 80.0
    assert l2["passed"] is True
    # Check presence of Phase 9 advanced statistical metrics
    alt_meta = l2["numeric_metrics"]["altitude_km"]
    assert "cohens_d_effect_size" in alt_meta
    assert alt_meta["cohens_d_effect_size"] < 0.25  # Negligible effect size
    assert "jensen_shannon_divergence" in alt_meta
    assert alt_meta["jensen_shannon_divergence"] < 0.25
    assert "bimodality_coefficient" in alt_meta
    assert "quantiles" in alt_meta
    assert "q50" in alt_meta["quantiles"]
    assert "tail_relative_error_q95" in alt_meta
    assert alt_meta["tail_relative_error_q95"] < 0.10


# =============================================================================
# 3. Privacy Audit & Differential Privacy Tests
# =============================================================================
def test_layer5_privacy_dcr_distribution_and_mia(orbital_catalog_fixture):
    gen = ReferenceBasedGenerator(seed=42)
    synth_df = gen.generate_from_reference(orbital_catalog_fixture, 300, enforce_physics=True)

    validator = IndependentValidator(random_state=42)
    rep = validator.validate(synth_df, orbital_catalog_fixture, domain="orbital_debris")
    l5 = rep["layer5_privacy"]

    assert l5["passed"] is True
    assert l5["exact_overlap_count"] == 0
    assert l5["exact_overlap_pct"] == 0.0
    assert l5["risk_rating"] == "LOW"
    assert "dcr_distribution" in l5
    assert l5["dcr_distribution"]["min_dcr"] > 1e-4
    assert l5["membership_inference_risk_rating"] == "LOW"


def test_differentially_private_mode_generation(orbital_catalog_fixture):
    gen = ReferenceBasedGenerator(seed=42)
    synth_dp = gen.generate_from_reference(
        orbital_catalog_fixture,
        target_rows=200,
        dp_mode=True,
        epsilon=0.5,
        delta=1e-5,
    )
    assert len(synth_dp) == 200
    validator = IndependentValidator(random_state=42)
    rep = validator.validate(synth_dp, orbital_catalog_fixture, domain="orbital_debris")
    # DP generation should not breach privacy
    assert rep["layer5_privacy"]["passed"] is True
    assert rep["layer5_privacy"]["exact_overlap_count"] == 0


# =============================================================================
# 4. Machine Learning Utility Hardening Tests
# =============================================================================
def test_layer6_ml_utility_multi_algorithm_and_seeds(orbital_catalog_fixture):
    gen = ReferenceBasedGenerator(seed=42)
    synth_df = gen.generate_from_reference(orbital_catalog_fixture, 300, enforce_physics=True)

    validator = IndependentValidator(random_state=42)
    rep = validator.validate(synth_df, orbital_catalog_fixture, domain="orbital_debris", target_col="collision_risk_category")
    l6 = rep["layer6_ml_utility"]

    assert l6["passed"] is True
    assert "random_forest" in l6
    assert "linear_model" in l6
    assert len(l6["seeds_evaluated"]) == 5
    assert l6["random_forest"]["TRTR_mean"] > 0.0
    assert l6["random_forest"]["TSTR_mean"] > 0.0
    assert l6["utility_ratio"] >= 0.70
    assert l6["kepler_physics_regression_r2"] >= 0.99


# =============================================================================
# 5. Orbital Mechanics Boundary & Invariant Tests
# =============================================================================
def test_orbital_plugin_boundary_conditions(orbital_catalog_fixture):
    plugin = OrbitalDebrisDomainPlugin()
    
    # 1. Normal dataset passes
    res_clean = plugin.validate_orbital_dataset(orbital_catalog_fixture)
    assert res_clean["all_physical_laws_satisfied"] is True
    assert res_clean["physical_compliance_score"] == 100.0

    # 2. Corrupt altitude: negative altitude
    corrupt_df = orbital_catalog_fixture.copy()
    corrupt_df.loc[0, "altitude_km"] = -50.0
    res_bad_alt = plugin.validate_orbital_dataset(corrupt_df)
    assert res_bad_alt["all_physical_laws_satisfied"] is False

    # 3. Corrupt eccentricity: parabolic e = 1.05
    corrupt_df2 = orbital_catalog_fixture.copy()
    corrupt_df2.loc[1, "eccentricity"] = 1.05
    res_bad_ecc = plugin.validate_orbital_dataset(corrupt_df2)
    assert res_bad_ecc["all_physical_laws_satisfied"] is False

    # 4. Corrupt inclination: out of bounds 195 deg
    corrupt_df3 = orbital_catalog_fixture.copy()
    corrupt_df3.loc[2, "inclination_deg"] = 195.0
    res_bad_inc = plugin.validate_orbital_dataset(corrupt_df3)
    assert res_bad_inc["all_physical_laws_satisfied"] is False
