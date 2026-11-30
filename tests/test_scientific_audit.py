"""Scientific Audit & Strict Gating Verification Tests."""
from __future__ import annotations

import math
import pytest
import numpy as np
import pandas as pd

from backend.app.generators.reference_generator import ReferenceBasedGenerator
from backend.app.validators.independent_validator import IndependentValidator
from backend.app.plugins.orbital_plugin import OrbitalDebrisDomainPlugin
from backend.app.feedback.improvement_loop import GenerationImprovementLoop


@pytest.fixture
def clean_orbital_df():
    df = pd.read_csv("orbital_debris_catalog.csv").head(200).copy()
    return df


def test_adversarial_kepler_violation_triggers_hard_gating(clean_orbital_df):
    """Verify that even a single Keplerian violation drops status to FAILED and grade to F."""
    corrupted_df = clean_orbital_df.copy()
    # Deliberately corrupt Kepler's Third law on the first record
    corrupted_df.loc[0, "orbital_period_min"] = 999.0

    validator = IndependentValidator(random_state=42)
    report = validator.validate(
        synthetic_df=corrupted_df,
        reference_df=clean_orbital_df,
        domain="orbital_debris",
    )

    # Hard gating assertions
    assert report["layer4_domain_physics"]["passed"] is False
    assert report["critical_failure"] is True
    assert "BREACH_OF_PHYSICAL_INVARIANTS" in report["failure_reasons"]
    assert report["status"] == "FAILED_BREACH_OF_PHYSICAL_INVARIANTS"
    assert report["grade"] == "F"
    assert report["overall_score"] < 60.0


def test_adversarial_privacy_leakage_triggers_hard_gating(clean_orbital_df):
    """Verify that exact record memorization triggers privacy failure and caps grade at F."""
    # Copy exact reference records into synthetic dataset without jitter
    memorized_df = clean_orbital_df.copy()

    validator = IndependentValidator(random_state=42)
    report = validator.validate(
        synthetic_df=memorized_df,
        reference_df=clean_orbital_df,
        domain="orbital_debris",
    )

    assert report["layer5_privacy"]["passed"] is False
    assert report["layer5_privacy"]["exact_overlap_pct"] == 100.0
    assert report["critical_failure"] is True
    assert report["grade"] == "F"


def test_self_healing_from_corrupted_bootstrap_generation(clean_orbital_df):
    """Verify that the feedback loop diagnoses physics breaches, adapts parameters, and logs all steps."""
    loop = GenerationImprovementLoop(random_state=42)
    res = loop.run_optimization_loop(
        reference_df=clean_orbital_df,
        target_rows=300,
        domain="orbital_debris",
        max_iterations=3,
        target_score=95.0,
        initial_params={"method": "bootstrap", "enforce_physics": False},
    )

    assert res["convergence_status"] in ("CONVERGED", "MAX_ITERATIONS_REACHED")
    assert res["total_iterations"] >= 2
    assert len(res["iteration_history"]) == res["total_iterations"]

    # Iteration 1 had physics failure
    iter1 = res["iteration_history"][0]
    assert iter1["grade"] == "F"
    assert any("Physics invariant breach" in d for d in iter1["deficiencies_diagnosed"])

    # Iteration 2 healed the physics
    iter2 = res["iteration_history"][1]
    assert iter2["parameters_applied"]["enforce_physics"] is True
    assert iter2["overall_score"] >= 90.0
    assert iter2["grade"] in ("A", "A+")
