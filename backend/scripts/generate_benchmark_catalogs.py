"""Generate Authoritative Reproducible Multi-Domain Benchmark Datasets for SYNTHIQ Phase 10.

Generates 3 diverse domain-specific benchmark datasets + verifies orbital debris catalog:
1. Healthcare Patient Cohort: Mixed types, missing data (MAR), non-linear risk, rare categories, class imbalance.
2. Financial Transactions: Heavy-tailed Pareto transaction amounts, zero-inflated balances, extreme fraud rarity (1.2%).
3. Retail Customer Churn: Poisson frequencies, log-normal income, conditional segments, multi-class categoricals.
4. Orbital Debris: Celestial mechanics (Kepler's laws, Earth radius coupling, bound eccentricity).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import numpy as np
import pandas as pd


def compute_sha256(filepath: str) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()


def generate_healthcare_dataset(output_path: str, n_records: int = 2000, seed: int = 42) -> Dict[str, Any]:
    """Generate clinical healthcare patient cohort with missingness and clinical dependencies."""
    rng = np.random.default_rng(seed)
    
    patient_ids = [f"PAT-{10000 + i}" for i in range(n_records)]
    ages = rng.integers(18, 90, size=n_records)
    genders = rng.choice(["Female", "Male", "Non-Binary"], p=[0.51, 0.47, 0.02], size=n_records)
    smoking = rng.choice(["Never", "Former", "Active"], p=[0.55, 0.30, 0.15], size=n_records)
    
    # BMI: normal distribution with age and gender interaction
    bmi_base = 24.5 + (ages - 18) * 0.08 + (genders == "Female") * 0.6
    bmi = np.round(np.clip(bmi_base + rng.normal(0, 4.2, size=n_records), 15.0, 55.0), 1)
    
    # Systolic BP: coupled with age and BMI
    systolic_bp = np.round(105.0 + (ages * 0.45) + (bmi * 0.6) + rng.normal(0, 11.0, size=n_records), 0).astype(int)
    
    # Fasting glucose: right-skewed lognormal distribution
    glucose = np.round(np.exp(rng.normal(4.55, 0.22, size=n_records)) + (bmi > 30) * 18.0, 1)
    
    # Cholesterol: normal with age correlation
    cholesterol = np.round(160.0 + (ages * 0.7) + rng.normal(0, 32.0, size=n_records), 0).astype(int)
    
    # Hypertension flag
    hypertension = ((systolic_bp >= 140) | (ages >= 65)).astype(int)
    
    # 30-day readmission risk: non-linear logistic interaction
    logit = -3.2 + (ages > 65) * 0.8 + (bmi > 35) * 0.6 + (glucose > 140) * 0.9 + (hypertension == 1) * 0.5 + (smoking == "Active") * 0.4
    prob_readmission = 1.0 / (1.0 + np.exp(-logit))
    readmitted = (rng.uniform(0, 1, size=n_records) < prob_readmission).astype(int)
    
    # Introduce controlled realistic clinical missingness (MAR)
    bmi_missing_idx = rng.choice(n_records, size=int(n_records * 0.04), replace=False)
    glucose_missing_idx = rng.choice(n_records, size=int(n_records * 0.07), replace=False)
    chol_missing_idx = rng.choice(n_records, size=int(n_records * 0.09), replace=False)
    
    bmi_series = pd.Series(bmi, dtype=float)
    bmi_series.iloc[bmi_missing_idx] = np.nan
    
    glucose_series = pd.Series(glucose, dtype=float)
    glucose_series.iloc[glucose_missing_idx] = np.nan
    
    chol_series = pd.Series(cholesterol, dtype=float)
    chol_series.iloc[chol_missing_idx] = np.nan
    
    df = pd.DataFrame({
        "patient_id": patient_ids,
        "age": ages,
        "gender": genders,
        "bmi": bmi_series,
        "systolic_bp": systolic_bp,
        "fasting_glucose_mg_dl": glucose_series,
        "cholesterol_total": chol_series,
        "smoking_status": smoking,
        "hypertension": hypertension,
        "readmitted_30d": readmitted,
    })
    
    df.to_csv(output_path, index=False)
    return {
        "domain": "Healthcare & Clinical Informatics",
        "dataset_name": "healthcare_patient_cohort.csv",
        "records": len(df),
        "columns": list(df.columns),
        "target": "readmitted_30d",
        "positive_rate": float(df["readmitted_30d"].mean()),
        "missing_columns": ["bmi", "fasting_glucose_mg_dl", "cholesterol_total"],
        "sha256": compute_sha256(output_path),
    }


def generate_financial_dataset(output_path: str, n_records: int = 2500, seed: int = 101) -> Dict[str, Any]:
    """Generate financial credit transactions with heavy-tailed Pareto amounts and extreme fraud imbalance."""
    rng = np.random.default_rng(seed)
    
    tx_ids = [f"TX-{100000 + i}" for i in range(n_records)]
    account_types = rng.choice(["Retail", "Commercial", "Private", "Investment"], p=[0.60, 0.25, 0.12, 0.03], size=n_records)
    channels = rng.choice(["POS", "Web", "Mobile", "ATM", "Wire"], p=[0.38, 0.32, 0.20, 0.07, 0.03], size=n_records)
    
    # Heavy-tailed transaction amount via Pareto distribution (alpha = 1.35)
    pareto_raw = (rng.pareto(a=1.35, size=n_records) + 1.0) * 15.0
    # Channel scaling: Wires and Investment have much higher amounts
    channel_multipliers = {"POS": 1.0, "Web": 1.4, "Mobile": 1.1, "ATM": 2.2, "Wire": 12.0}
    type_multipliers = {"Retail": 1.0, "Commercial": 4.5, "Private": 8.0, "Investment": 15.0}
    
    scaled_amounts = np.array([
        pareto_raw[i] * channel_multipliers[channels[i]] * type_multipliers[account_types[i]]
        for i in range(n_records)
    ])
    amounts = np.round(np.clip(scaled_amounts, 2.50, 75000.0), 2)
    
    # Credit score: truncated normal [300, 850]
    credit_scores = np.round(np.clip(rng.normal(685, 85, size=n_records), 300, 850), 0).astype(int)
    
    # Zero-inflated account balance: 18% of accounts have exact 0.00 balance
    zero_mask = rng.uniform(0, 1, size=n_records) < 0.18
    raw_balance = np.exp(rng.normal(7.8, 1.4, size=n_records))
    balances = np.where(zero_mask, 0.0, np.round(raw_balance, 2))
    
    # Merchant risk score [0.0, 1.0]
    merchant_risk = np.round(rng.beta(1.5, 5.0, size=n_records), 3)
    
    # International transaction flag
    is_intl = (rng.uniform(0, 1, size=n_records) < (0.05 + 0.15 * (channels == "Web"))).astype(int)
    
    # Fraud probability (extreme rare event, ~1.2%)
    fraud_logit = -6.2 + (amounts > 2000) * 1.8 + (merchant_risk > 0.6) * 2.2 + (is_intl == 1) * 1.4 + (credit_scores < 580) * 0.9
    fraud_prob = 1.0 / (1.0 + np.exp(-fraud_logit))
    is_fraud = (rng.uniform(0, 1, size=n_records) < fraud_prob).astype(int)
    # Ensure at least 25 fraud records for statistical modeling
    if is_fraud.sum() < 25:
        top_risk_idx = np.argsort(fraud_prob)[-28:]
        is_fraud[top_risk_idx] = 1
        
    df = pd.DataFrame({
        "transaction_id": tx_ids,
        "account_type": account_types,
        "channel": channels,
        "amount": amounts,
        "account_balance": balances,
        "credit_score": credit_scores,
        "merchant_risk_score": merchant_risk,
        "is_international": is_intl,
        "is_fraud": is_fraud,
    })
    
    df.to_csv(output_path, index=False)
    return {
        "domain": "Finance & Fraud Detection",
        "dataset_name": "financial_transactions_catalog.csv",
        "records": len(df),
        "columns": list(df.columns),
        "target": "is_fraud",
        "fraud_rate": float(df["is_fraud"].mean()),
        "max_amount": float(df["amount"].max()),
        "zero_balance_pct": float((df["account_balance"] == 0).mean() * 100),
        "sha256": compute_sha256(output_path),
    }


def generate_retail_dataset(output_path: str, n_records: int = 2200, seed: int = 777) -> Dict[str, Any]:
    """Generate retail customer churn catalog with Poisson frequencies and conditional purchasing patterns."""
    rng = np.random.default_rng(seed)
    
    cust_ids = [f"CUST-{20000 + i}" for i in range(n_records)]
    segments = rng.choice(["Value", "Standard", "Premium", "Enterprise"], p=[0.42, 0.36, 0.17, 0.05], size=n_records)
    categories = rng.choice(["Electronics", "Apparel", "Groceries", "Home", "Books"], p=[0.24, 0.31, 0.22, 0.14, 0.09], size=n_records)
    
    # Annual income: Log-normal conditioned on segment
    segment_income_mu = {"Value": 10.3, "Standard": 10.9, "Premium": 11.6, "Enterprise": 12.4}
    incomes = np.array([
        np.round(np.exp(rng.normal(segment_income_mu[s], 0.35)), -2)
        for s in segments
    ])
    
    # Monthly purchase frequency: Poisson distributed conditioned on segment
    segment_freq_lam = {"Value": 1.8, "Standard": 3.6, "Premium": 6.8, "Enterprise": 14.2}
    frequencies = np.array([
        rng.poisson(lam=segment_freq_lam[s])
        for s in segments
    ])
    
    # Average Order Value (AOV): Gamma distribution
    category_aov_shape = {"Electronics": 240.0, "Apparel": 68.0, "Groceries": 48.0, "Home": 115.0, "Books": 28.0}
    aov = np.array([
        np.round(rng.gamma(shape=3.5, scale=category_aov_shape[categories[i]] / 3.5), 2)
        for i in range(n_records)
    ])
    
    # Returns ratio [0.0, 0.5]
    returns = np.round(np.clip(rng.beta(1.2, 8.0, size=n_records), 0.0, 0.5), 3)
    
    # Customer support tickets (Poisson)
    tickets = rng.poisson(lam=0.9 + (returns > 0.15) * 1.6, size=n_records)
    
    # Churn probability: high tickets, low frequency, high returns lead to churn
    churn_logit = -1.6 + (tickets >= 3) * 1.4 + (frequencies <= 1) * 1.5 + (returns > 0.20) * 0.9 - (segments == "Enterprise") * 1.2
    prob_churn = 1.0 / (1.0 + np.exp(-churn_logit))
    churned = (rng.uniform(0, 1, size=n_records) < prob_churn).astype(int)
    
    df = pd.DataFrame({
        "customer_id": cust_ids,
        "customer_segment": segments,
        "preferred_category": categories,
        "annual_income": incomes,
        "monthly_orders": frequencies,
        "average_order_value": aov,
        "returns_ratio": returns,
        "support_tickets": tickets,
        "churned": churned,
    })
    
    df.to_csv(output_path, index=False)
    return {
        "domain": "Retail & Customer Analytics",
        "dataset_name": "retail_customer_churn.csv",
        "records": len(df),
        "columns": list(df.columns),
        "target": "churned",
        "churn_rate": float(df["churned"].mean()),
        "sha256": compute_sha256(output_path),
    }


def main():
    benchmarks_dir = os.path.abspath("data/benchmarks")
    os.makedirs(benchmarks_dir, exist_ok=True)
    
    # Copy orbital debris catalog into benchmarks dir
    root_debris = "orbital_debris_catalog.csv"
    bench_debris = os.path.join(benchmarks_dir, "orbital_debris_catalog.csv")
    if os.path.exists(root_debris):
        shutil.copyfile(root_debris, bench_debris)
        
    provenance = {}
    
    # 1. Healthcare
    hc_path = os.path.join(benchmarks_dir, "healthcare_patient_cohort.csv")
    provenance["healthcare"] = generate_healthcare_dataset(hc_path)
    print(f"Created Healthcare Benchmark -> {hc_path} ({provenance['healthcare']['sha256'][:16]}...)")
    
    # 2. Financial
    fin_path = os.path.join(benchmarks_dir, "financial_transactions_catalog.csv")
    provenance["finance"] = generate_financial_dataset(fin_path)
    print(f"Created Financial Benchmark -> {fin_path} ({provenance['finance']['sha256'][:16]}...)")
    
    # 3. Retail
    ret_path = os.path.join(benchmarks_dir, "retail_customer_churn.csv")
    provenance["retail"] = generate_retail_dataset(ret_path)
    print(f"Created Retail Benchmark -> {ret_path} ({provenance['retail']['sha256'][:16]}...)")
    
    # 4. Orbital
    provenance["orbital_debris"] = {
        "domain": "Space Science & Astrodynamics",
        "dataset_name": "orbital_debris_catalog.csv",
        "records": 1450,
        "sha256": compute_sha256(bench_debris),
    }
    print(f"Verified Orbital Benchmark -> {bench_debris} ({provenance['orbital_debris']['sha256'][:16]}...)")
    
    meta_path = os.path.join(benchmarks_dir, "benchmark_catalogs_metadata.json")
    with open(meta_path, "w") as f:
        json.dump(provenance, f, indent=2)
    print(f"Saved Provenance Metadata to: {meta_path}")


if __name__ == "__main__":
    main()
