"""Multi-Domain Scientific Benchmark Suite for SYNTHIQ Phase 10.

Runs standardized rigorous evaluation across 4 distinct domains:
1. Healthcare (Clinical Patient Cohort with Missingness & Risk Interactions)
2. Finance (Credit Transactions with Heavy-Tailed Pareto Amounts & Zero-Inflation)
3. Retail (Customer Churn with Multi-Class Segments & Poisson Counts)
4. Space Astrodynamics (Orbital Debris with Keplerian Physical Laws)

Compares SYNTHIQ Universal Generator against established baselines:
- Baseline A: Independent Marginal Sampling
- Baseline B: Standard Gaussian Copula
- Model C: SYNTHIQ Universal Adaptive Engine
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import time
from datetime import datetime
from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd

from backend.app.generators.reference_generator import ReferenceBasedGenerator
from backend.app.generators.universal_generator import UniversalGeneralizationGenerator
from backend.app.validators.independent_validator import IndependentValidator


class NpEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.bool_, bool)):
            return bool(obj)
        if isinstance(obj, (np.integer, int)):
            return int(obj)
        if isinstance(obj, (np.floating, float)):
            val = float(obj)
            return 0.0 if math.isnan(val) or math.isinf(val) else val
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


def sha256_dataframe(df: pd.DataFrame) -> str:
    """Calculate deterministic SHA-256 hash of a dataframe's CSV content."""
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    return hashlib.sha256(csv_bytes).hexdigest()


class MultiDomainBenchmarkSuite:
    """Standardized multi-domain benchmarking framework."""

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.validator = IndependentValidator(random_state=random_state)
        self.rng = np.random.default_rng(random_state)

    def generate_independent_marginal_baseline(self, ref_df: pd.DataFrame, n_target: int) -> pd.DataFrame:
        """Baseline A: Independent Marginal Sampling (destroys all cross-feature dependencies)."""
        synth: Dict[str, Any] = {}
        for col in ref_df.columns:
            s = ref_df[col].dropna()
            if len(s) == 0:
                synth[col] = np.full(n_target, np.nan)
            elif "id" in col.lower() and ref_df[col].nunique() == len(ref_df):
                synth[col] = [f"BASE-{10000 + i}" for i in range(n_target)]
            else:
                idx = self.rng.integers(0, len(s), size=n_target)
                synth[col] = s.iloc[idx].values
        return pd.DataFrame(synth, columns=ref_df.columns)

    def generate_standard_gaussian_copula_baseline(self, ref_df: pd.DataFrame, n_target: int) -> pd.DataFrame:
        """Baseline B: Standard Gaussian Copula (samples categoricals independently, unconditioned)."""
        gen = ReferenceBasedGenerator(seed=self.random_state)
        return gen.generate_from_reference(ref_df, n_target, method="gaussian_copula", enforce_physics=False)

    def run_suite(self) -> Dict[str, Any]:
        """Execute full benchmark across all 4 domains."""
        domains_config = [
            {
                "domain_key": "healthcare",
                "domain_name": "Healthcare & Clinical Informatics",
                "file_path": "data/benchmarks/healthcare_patient_cohort.csv",
                "target_col": "readmitted_30d",
                "target_type": "classification",
                "target_rows": 2000,
                "notes": "Clinical patient cohort with missingness (MAR), right-skewed glucose, and non-linear risk interactions.",
            },
            {
                "domain_key": "finance",
                "domain_name": "Finance & Fraud Detection",
                "file_path": "data/benchmarks/financial_transactions_catalog.csv",
                "target_col": "is_fraud",
                "target_type": "classification",
                "target_rows": 2500,
                "notes": "Transaction catalog with heavy-tailed Pareto amounts, zero-inflated account balances, and extreme fraud rarity.",
            },
            {
                "domain_key": "retail",
                "domain_name": "Retail & Customer Analytics",
                "file_path": "data/benchmarks/retail_customer_churn.csv",
                "target_col": "churned",
                "target_type": "classification",
                "target_rows": 2200,
                "notes": "Customer lifetime analytics with Poisson purchase frequencies and multi-class segment conditional distributions.",
            },
            {
                "domain_key": "orbital_debris",
                "domain_name": "Space Science & Astrodynamics",
                "file_path": "data/benchmarks/orbital_debris_catalog.csv",
                "target_col": "collision_risk_category",
                "target_type": "classification",
                "target_rows": 1450,
                "notes": "Strict celestial astrodynamics catalog obeying Kepler's Third Law and Earth radius coupling invariants.",
            },
        ]

        benchmark_results: Dict[str, Any] = {
            "metadata": {
                "benchmark_title": "SYNTHIQ Multi-Domain Generalization & Reliability Benchmark",
                "phase": "Phase 10 Universal Cross-Domain Hardening",
                "timestamp": datetime.now().isoformat(),
                "python_version": sys.version.split()[0],
                "evaluated_domains": [d["domain_name"] for d in domains_config],
                "tested_generators": [
                    "Independent Marginal Baseline",
                    "Standard Gaussian Copula Baseline",
                    "SYNTHIQ Universal Adaptive Engine",
                ],
            },
            "domains": {},
        }

        universal_gen = ReferenceBasedGenerator(seed=self.random_state)

        for d_cfg in domains_config:
            d_key = d_cfg["domain_key"]
            d_name = d_cfg["domain_name"]
            csv_path = d_cfg["file_path"]
            target_col = d_cfg["target_col"]
            n_target = d_cfg["target_rows"]

            print(f"\n=======================================================")
            print(f"Benchmarking Domain: {d_name} ({csv_path})")
            print(f"=======================================================")

            if not os.path.exists(csv_path):
                print(f"Error: {csv_path} not found. Skipping domain.")
                continue

            ref_df = pd.read_csv(csv_path)
            ref_hash = sha256_dataframe(ref_df)

            domain_report: Dict[str, Any] = {
                "domain_metadata": {
                    "domain_name": d_name,
                    "catalog_file": csv_path,
                    "reference_rows": len(ref_df),
                    "reference_columns_count": len(ref_df.columns),
                    "reference_sha256": ref_hash,
                    "target_column": target_col,
                    "target_type": d_cfg["target_type"],
                    "domain_notes": d_cfg["notes"],
                },
                "models": {},
            }

            # Model 1: Independent Marginal Sampling
            print("Running Model 1: Independent Marginal Baseline...")
            t0 = time.perf_counter()
            synth_base_a = self.generate_independent_marginal_baseline(ref_df, n_target)
            gen_time_base_a = round(time.perf_counter() - t0, 4)
            val_base_a = self.validator.validate(synth_base_a, ref_df, domain=d_key, target_col=target_col)

            domain_report["models"]["independent_marginal_baseline"] = {
                "generator_name": "Independent Marginal Sampling",
                "generation_time_seconds": gen_time_base_a,
                "overall_score": val_base_a["overall_score"],
                "grade": val_base_a["grade"],
                "status": val_base_a["status"],
                "mixed_association_mae": val_base_a["layer3_relationships"].get("mixed_association_mae", 0.0),
                "wasserstein_distance": val_base_a["layer2_statistical"].get("average_normalized_wasserstein", 0.0),
                "exact_overlap_pct": val_base_a["layer5_privacy"].get("exact_overlap_pct", 0.0),
                "min_dcr": val_base_a["layer5_privacy"].get("min_nearest_neighbor_distance", 1.0),
                "ml_utility_ratio": val_base_a["layer6_ml_utility"].get("utility_ratio", 1.0),
                "physical_compliance_score": val_base_a["layer4_domain_physics"].get("score", 100.0),
            }

            # Model 2: Standard Gaussian Copula Baseline
            print("Running Model 2: Standard Gaussian Copula Baseline...")
            t0 = time.perf_counter()
            synth_base_b = self.generate_standard_gaussian_copula_baseline(ref_df, n_target)
            gen_time_base_b = round(time.perf_counter() - t0, 4)
            val_base_b = self.validator.validate(synth_base_b, ref_df, domain=d_key, target_col=target_col)

            domain_report["models"]["standard_gaussian_copula"] = {
                "generator_name": "Standard Gaussian Copula Baseline",
                "generation_time_seconds": gen_time_base_b,
                "overall_score": val_base_b["overall_score"],
                "grade": val_base_b["grade"],
                "status": val_base_b["status"],
                "mixed_association_mae": val_base_b["layer3_relationships"].get("mixed_association_mae", 0.0),
                "wasserstein_distance": val_base_b["layer2_statistical"].get("average_normalized_wasserstein", 0.0),
                "exact_overlap_pct": val_base_b["layer5_privacy"].get("exact_overlap_pct", 0.0),
                "min_dcr": val_base_b["layer5_privacy"].get("min_nearest_neighbor_distance", 1.0),
                "ml_utility_ratio": val_base_b["layer6_ml_utility"].get("utility_ratio", 1.0),
                "physical_compliance_score": val_base_b["layer4_domain_physics"].get("score", 100.0),
            }

            # Model 3: SYNTHIQ Universal Adaptive Engine
            print("Running Model 3: SYNTHIQ Universal Adaptive Engine...")
            t0 = time.perf_counter()
            synth_synthiq = universal_gen.generate_from_reference(
                reference_df=ref_df,
                target_rows=n_target,
                method="universal",
                enforce_physics=(d_key == "orbital_debris"),
                preserve_missingness=True,
            )
            gen_time_synthiq = round(time.perf_counter() - t0, 4)
            val_synthiq = self.validator.validate(synth_synthiq, ref_df, domain=d_key, target_col=target_col)

            print(f"  SYNTHIQ Result: Score {val_synthiq['overall_score']} ({val_synthiq['grade']}) | Status: {val_synthiq['status']}")
            print(f"  Mixed MAE: {val_synthiq['layer3_relationships'].get('mixed_association_mae')} | Min DCR: {val_synthiq['layer5_privacy'].get('min_nearest_neighbor_distance')}")
            print(f"  ML Utility Ratio: {val_synthiq['layer6_ml_utility'].get('utility_ratio')}")

            domain_report["models"]["synthiq_universal_engine"] = {
                "generator_name": "SYNTHIQ Universal Adaptive Engine",
                "generation_time_seconds": gen_time_synthiq,
                "synthetic_sha256": sha256_dataframe(synth_synthiq),
                "overall_score": val_synthiq["overall_score"],
                "grade": val_synthiq["grade"],
                "status": val_synthiq["status"],
                "summary": val_synthiq["summary"],
                "layer1_structural": val_synthiq["layer1_structural"],
                "layer2_statistical": val_synthiq["layer2_statistical"],
                "layer3_relationships": val_synthiq["layer3_relationships"],
                "layer4_domain_physics": val_synthiq["layer4_domain_physics"],
                "layer5_privacy": val_synthiq["layer5_privacy"],
                "layer6_ml_utility": val_synthiq["layer6_ml_utility"],
            }

            benchmark_results["domains"][d_key] = domain_report

        out_path = "MULTI_DOMAIN_BENCHMARK_RESULTS.json"
        with open(out_path, "w") as f:
            json.dump(benchmark_results, f, indent=2, cls=NpEncoder)

        # Also copy to frontend public directory
        frontend_public_dest = "frontend/public/MULTI_DOMAIN_BENCHMARK_RESULTS.json"
        with open(frontend_public_dest, "w") as f:
            json.dump(benchmark_results, f, indent=2, cls=NpEncoder)

        print(f"\n[SUCCESS] Multi-Domain Benchmark Complete. Results exported to: {out_path}")
        return benchmark_results


if __name__ == "__main__":
    suite = MultiDomainBenchmarkSuite(random_state=42)
    suite.run_suite()
