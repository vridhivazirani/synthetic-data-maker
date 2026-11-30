"""Phase 10 Comprehensive Multi-Domain Generalization & Reliability Test Suite."""
import math
import numpy as np
import pandas as pd
import pytest

from backend.app.generators.universal_generator import UniversalGeneralizationGenerator
from backend.app.generators.reference_generator import ReferenceBasedGenerator
from backend.app.validators.independent_validator import IndependentValidator


@pytest.fixture
def healthcare_sample_df():
    # 100-row sample healthcare dataset with missingness
    rng = np.random.default_rng(42)
    ages = rng.integers(20, 80, size=100)
    genders = rng.choice(["Female", "Male"], size=100)
    bmi = np.round(22.0 + (ages * 0.1) + rng.normal(0, 3, size=100), 1)
    glucose = np.round(np.exp(rng.normal(4.5, 0.2, size=100)), 1)
    
    # Introduce controlled missingness
    bmi_s = pd.Series(bmi, dtype=float)
    bmi_s.iloc[rng.choice(100, 5, replace=False)] = np.nan
    
    gluc_s = pd.Series(glucose, dtype=float)
    gluc_s.iloc[rng.choice(100, 8, replace=False)] = np.nan
    
    readmitted = (glucose > 110).astype(int)
    
    return pd.DataFrame({
        "patient_id": [f"PAT-{i}" for i in range(100)],
        "age": ages,
        "gender": genders,
        "bmi": bmi_s,
        "fasting_glucose": gluc_s,
        "readmitted": readmitted,
    })


@pytest.fixture
def financial_sample_df():
    # 100-row sample financial dataset with heavy tail and zero inflation
    rng = np.random.default_rng(101)
    amounts = (rng.pareto(1.3, size=100) + 1.0) * 15.0
    balances = np.where(rng.uniform(0, 1, size=100) < 0.20, 0.0, rng.uniform(100, 5000, size=100))
    is_fraud = (amounts > 500).astype(int)
    
    return pd.DataFrame({
        "tx_id": [f"TX-{i}" for i in range(100)],
        "channel": rng.choice(["POS", "Web", "ATM"], size=100),
        "amount": np.round(amounts, 2),
        "account_balance": np.round(balances, 2),
        "is_fraud": is_fraud,
    })


# =============================================================================
# 1. Universal Generator Multi-Domain Tests
# =============================================================================
def test_universal_generator_healthcare_missingness(healthcare_sample_df):
    gen = UniversalGeneralizationGenerator(seed=42)
    synth_df, audit = gen.generate(healthcare_sample_df, target_rows=150, preserve_missingness=True)
    
    assert len(synth_df) == 150
    assert set(synth_df.columns) == set(healthcare_sample_df.columns)
    # Check that missingness was preserved in BMI and Glucose
    assert synth_df["bmi"].isnull().sum() > 0
    assert synth_df["fasting_glucose"].isnull().sum() > 0
    assert audit["missingness_columns"] != []


def test_universal_generator_financial_hurdle_and_heavy_tail(financial_sample_df):
    gen = UniversalGeneralizationGenerator(seed=101)
    synth_df, audit = gen.generate(financial_sample_df, target_rows=200)
    
    assert len(synth_df) == 200
    # Zero inflation check in account_balance
    zero_ratio = float(np.mean(synth_df["account_balance"] == 0))
    assert 0.10 <= zero_ratio <= 0.35
    # Heavy tail check: max amount should exceed 75th percentile significantly
    p75 = np.percentile(synth_df["amount"], 75)
    assert synth_df["amount"].max() > p75 * 2.0


# =============================================================================
# 2. Advanced Privacy Audit: Mixed-Type DCR & Real MIA Attack Tests
# =============================================================================
def test_mixed_type_dcr_and_shadow_mia(healthcare_sample_df):
    gen = ReferenceBasedGenerator(seed=42)
    synth_df = gen.generate_from_reference(healthcare_sample_df, target_rows=150)
    
    validator = IndependentValidator(random_state=42)
    rep = validator.validate(synth_df, healthcare_sample_df, domain="healthcare", target_col="readmitted")
    l5 = rep["layer5_privacy"]
    
    assert l5["passed"] is True
    assert l5["exact_overlap_count"] == 0
    assert l5["exact_overlap_pct"] == 0.0
    assert "membership_inference_attack" in l5
    assert l5["membership_inference_attack"]["evaluated"] is True
    # Real MIA ROC-AUC should be near 0.50 (no advantage over random guessing)
    auc = l5["membership_inference_attack"]["roc_auc"]
    assert 0.40 <= auc <= 0.65
    assert l5["membership_inference_risk_rating"] in ("LOW", "MODERATE")


# =============================================================================
# 3. Robustness & Adversarial Edge Cases Tests
# =============================================================================
def test_edge_cases_constant_and_all_null_columns():
    rng = np.random.default_rng(42)
    df_edge = pd.DataFrame({
        "id": [f"ID-{i}" for i in range(50)],
        "constant_num": np.full(50, 42.0),
        "constant_cat": ["FIXED"] * 50,
        "all_null_col": [np.nan] * 50,
        "varying_num": rng.normal(10, 2, size=50),
    })
    
    gen = UniversalGeneralizationGenerator(seed=42)
    synth_df, audit = gen.generate(df_edge, target_rows=100)
    
    assert len(synth_df) == 100
    assert np.allclose(synth_df["constant_num"], 42.0)
    assert (synth_df["constant_cat"] == "FIXED").all()
    assert synth_df["all_null_col"].isnull().all()


def test_normalized_ml_utility_with_dummy_baseline(healthcare_sample_df):
    gen = ReferenceBasedGenerator(seed=42)
    synth_df = gen.generate_from_reference(healthcare_sample_df, target_rows=150)
    
    validator = IndependentValidator(random_state=42)
    rep = validator.validate(synth_df, healthcare_sample_df, domain="healthcare", target_col="readmitted")
    l6 = rep["layer6_ml_utility"]
    
    assert l6["passed"] is True
    assert "majority_baseline_score" in l6
    assert "normalized_utility_above_baseline" in l6
    assert len(l6["seeds_evaluated"]) == 5
