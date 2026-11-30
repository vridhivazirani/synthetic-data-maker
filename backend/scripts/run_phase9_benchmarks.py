"""Authoritative Phase 9 Scientific Benchmark Pipeline for SYNTHIQ Platform."""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import time
from datetime import datetime
from typing import Any, Dict, List
import numpy as np
import pandas as pd

from backend.app.generators.reference_generator import ReferenceBasedGenerator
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


def run_benchmark():
    catalog_path = "orbital_debris_catalog.csv"
    if not os.path.exists(catalog_path):
        print(f"Error: {catalog_path} not found.")
        sys.exit(1)

    print(f"[{datetime.now().isoformat()}] Loading reference catalog: {catalog_path}")
    ref_df = pd.read_csv(catalog_path)
    ref_hash = sha256_dataframe(ref_df)
    n_ref = len(ref_df)
    print(f"Loaded {n_ref} records, {len(ref_df.columns)} columns. SHA-256: {ref_hash}")

    experiments = [
        {"name": "Experiment A (1:1 Ratio)", "rows": 1450, "seed": 42},
        {"name": "Experiment B (3.45x Oversampling)", "rows": 5000, "seed": 101},
        {"name": "Experiment C (6.90x High-Scale)", "rows": 10000, "seed": 2024},
    ]

    benchmark_output: Dict[str, Any] = {
        "metadata": {
            "platform": "SYNTHIQ Universal AI Synthetic Data Intelligence Platform",
            "phase": "Phase 9 Advanced Scientific Hardening & Mixed-Type Dependency Preservation",
            "timestamp": datetime.now().isoformat(),
            "reference_catalog": catalog_path,
            "reference_rows": n_ref,
            "reference_sha256": ref_hash,
            "python_version": sys.version.split()[0],
            "frameworks": ["NumPy", "SciPy", "Pandas", "Scikit-Learn", "FastAPI"],
            "generator_engine": "MixedTypePreservationEngine (Category-Conditioned Gaussian Copula + Laplace Smoothing)",
            "validator_engine": "IndependentValidator 6-Layer Multi-Algorithm Multi-Seed Scientific Engine",
        },
        "experiments": {},
    }

    generator = ReferenceBasedGenerator(seed=42)
    validator = IndependentValidator(random_state=42)

    for exp in experiments:
        exp_name = exp["name"]
        target_rows = exp["rows"]
        exp_seed = exp["seed"]
        print(f"\n=======================================================")
        print(f"Running {exp_name} -> Target Rows: {target_rows}, Seed: {exp_seed}")
        print(f"=======================================================")

        # 1. Generation Phase
        gen_start = time.perf_counter()
        synth_df = generator.generate_from_reference(
            reference_df=ref_df,
            target_rows=target_rows,
            method="mixed_copula",
            enforce_physics=True,
            jitter_ratio=0.015,
        )
        gen_duration = round(time.perf_counter() - gen_start, 3)
        synth_hash = sha256_dataframe(synth_df)
        print(f"Generation complete in {gen_duration}s. Synthetic SHA-256: {synth_hash}")

        # 2. Validation Phase
        val_start = time.perf_counter()
        val_report = validator.validate(
            synthetic_df=synth_df,
            reference_df=ref_df,
            domain="orbital_debris",
            target_col="collision_risk_category",
        )
        val_duration = round(time.perf_counter() - val_start, 3)
        print(f"Validation complete in {val_duration}s.")
        print(f"  Overall Score: {val_report['overall_score']} | Grade: {val_report['grade']} | Status: {val_report['status']}")
        print(f"  Layer 1 Structural: {val_report['layer1_structural']['score']}")
        print(f"  Layer 2 Statistical: {val_report['layer2_statistical']['score']} (Avg Wasserstein: {val_report['layer2_statistical']['average_normalized_wasserstein']})")
        print(f"  Layer 3 Relationships: {val_report['layer3_relationships']['score']} (Mixed Association MAE: {val_report['layer3_relationships']['mixed_association_mae']})")
        print(f"  Layer 4 Astrodynamics: {val_report['layer4_domain_physics']['score']} (All Satisfied: {val_report['layer4_domain_physics']['passed']})")
        print(f"  Layer 5 Privacy: {val_report['layer5_privacy']['score']} (Exact Overlap: {val_report['layer5_privacy']['exact_overlap_pct']}%, Min DCR: {val_report['layer5_privacy']['dcr_distribution']['min_dcr']})")
        print(f"  Layer 6 ML Utility: {val_report['layer6_ml_utility']['score']} (Utility Ratio: {val_report['layer6_ml_utility']['utility_ratio']}, Kepler R^2: {val_report['layer6_ml_utility']['kepler_physics_regression_r2']})")

        benchmark_output["experiments"][exp_name] = {
            "target_rows": target_rows,
            "seed": exp_seed,
            "synthetic_sha256": synth_hash,
            "generation_duration_seconds": gen_duration,
            "validation_duration_seconds": val_duration,
            "overall_score": val_report["overall_score"],
            "grade": val_report["grade"],
            "status": val_report["status"],
            "summary": val_report["summary"],
            "layer1_structural": val_report["layer1_structural"],
            "layer2_statistical": val_report["layer2_statistical"],
            "layer3_relationships": val_report["layer3_relationships"],
            "layer4_domain_physics": val_report["layer4_domain_physics"],
            "layer5_privacy": val_report["layer5_privacy"],
            "layer6_ml_utility": val_report["layer6_ml_utility"],
        }

    output_path = "VERIFIED_BENCHMARK_RESULTS.json"
    with open(output_path, "w") as f:
        json.dump(benchmark_output, f, indent=2, cls=NpEncoder)

    print(f"\n[SUCCESS] Authoritative benchmark results exported to: {output_path}")


if __name__ == "__main__":
    run_benchmark()
