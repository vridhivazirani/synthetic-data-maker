"""Benchmark execution script for Orbital Debris Synthetic Data Experiments (A, B, C)."""
import json
import time
import numpy as np
import pandas as pd

from backend.app.generators.reference_generator import ReferenceBasedGenerator
from backend.app.validators.independent_validator import IndependentValidator


def run_benchmark():
    print("Loading reference ground truth: orbital_debris_catalog.csv...")
    ref_df = pd.read_csv("orbital_debris_catalog.csv")
    print(f"Loaded reference catalog: {ref_df.shape[0]} rows, {ref_df.shape[1]} columns.\n")

    experiments = [
        {"name": "Experiment A (Catalog Mirror)", "target_rows": 1450},
        {"name": "Experiment B (Scaled Operations)", "target_rows": 5000},
        {"name": "Experiment C (Stress Catalog)", "target_rows": 10000},
    ]

    generator = ReferenceBasedGenerator(seed=42)
    validator = IndependentValidator(random_state=42)

    results = {
        "benchmark_timestamp": pd.Timestamp.now().isoformat(),
        "reference_metadata": {
            "catalog": "orbital_debris_catalog.csv",
            "records": len(ref_df),
            "columns": list(ref_df.columns),
            "risk_distribution": ref_df["collision_risk_category"].value_counts(normalize=True).round(4).to_dict(),
        },
        "experiments": {},
    }

    for exp in experiments:
        exp_name = exp["name"]
        n_rows = exp["target_rows"]
        print(f"=== Starting {exp_name}: Target {n_rows} rows ===")

        # Measure Generation Time
        t0 = time.perf_counter()
        synth_df = generator.generate_from_reference(
            reference_df=ref_df,
            target_rows=n_rows,
            method="gaussian_copula",
            enforce_physics=True,
        )
        gen_time_sec = round(time.perf_counter() - t0, 3)
        print(f"Generated {len(synth_df)} rows in {gen_time_sec}s.")

        # Measure Validation Time
        t1 = time.perf_counter()
        val_res = validator.validate(
            synthetic_df=synth_df,
            reference_df=ref_df,
            domain="orbital_debris",
            target_col="collision_risk_category",
        )
        val_time_sec = round(time.perf_counter() - t1, 3)
        print(f"Validated across 6 layers in {val_time_sec}s. Overall Score: {val_res['overall_score']} ({val_res['grade']})\n")

        # Compare risk distributions
        synth_risk_dist = synth_df["collision_risk_category"].value_counts(normalize=True).round(4).to_dict()

        exp_result = {
            "target_rows": n_rows,
            "generated_rows": len(synth_df),
            "generation_time_seconds": gen_time_sec,
            "validation_time_seconds": val_time_sec,
            "overall_score": val_res["overall_score"],
            "grade": val_res["grade"],
            "status": val_res["status"],
            "layer1_structural": {
                "score": val_res["layer1_structural"]["score"],
                "passed": val_res["layer1_structural"]["passed"],
                "null_percentage": val_res["layer1_structural"]["null_percentage"],
                "duplicate_percentage": val_res["layer1_structural"]["duplicate_percentage"],
                "schema_match": val_res["layer1_structural"]["schema_match"],
            },
            "layer2_statistical": {
                "score": val_res["layer2_statistical"]["score"],
                "passed": val_res["layer2_statistical"]["passed"],
                "ks_passed_rate": val_res["layer2_statistical"]["ks_passed_rate"],
                "average_normalized_wasserstein": val_res["layer2_statistical"]["average_normalized_wasserstein"],
                "numeric_metrics": val_res["layer2_statistical"]["numeric_metrics"],
            },
            "layer3_relationships": {
                "score": val_res["layer3_relationships"]["score"],
                "passed": val_res["layer3_relationships"]["passed"],
                "correlation_mae": val_res["layer3_relationships"]["mean_absolute_correlation_error"],
                "correlation_preservation_rate": val_res["layer3_relationships"]["correlation_preservation_rate"],
                "sign_flips_count": val_res["layer3_relationships"]["sign_flips_count"],
            },
            "layer4_domain_physics": {
                "score": val_res["layer4_domain_physics"]["score"],
                "passed": val_res["layer4_domain_physics"]["passed"],
                "invalid_records_count": val_res["layer4_domain_physics"]["invalid_records_count"],
                "invalid_record_percentage": val_res["layer4_domain_physics"]["invalid_record_percentage"],
                "checks": val_res["layer4_domain_physics"]["checks"],
            },
            "layer5_privacy": {
                "score": val_res["layer5_privacy"]["score"],
                "passed": val_res["layer5_privacy"]["passed"],
                "exact_overlap_count": val_res["layer5_privacy"]["exact_overlap_count"],
                "exact_overlap_pct": val_res["layer5_privacy"]["exact_overlap_pct"],
                "median_nearest_neighbor_distance": val_res["layer5_privacy"]["median_nearest_neighbor_distance"],
                "nist_sp_800_226_compliance": val_res["layer5_privacy"]["nist_sp_800_226_compliance"],
            },
            "layer6_ml_utility": {
                "score": val_res["layer6_ml_utility"]["score"],
                "passed": val_res["layer6_ml_utility"]["passed"],
                "metric": val_res["layer6_ml_utility"].get("metric"),
                "TRTR_score": val_res["layer6_ml_utility"].get("TRTR_score"),
                "TSTR_score": val_res["layer6_ml_utility"].get("TSTR_score"),
                "utility_ratio": val_res["layer6_ml_utility"].get("utility_ratio"),
                "verdict": val_res["layer6_ml_utility"].get("verdict"),
            },
            "risk_category_distribution": {
                "reference": results["reference_metadata"]["risk_distribution"],
                "synthetic": synth_risk_dist,
            },
        }

        results["experiments"][exp_name] = exp_result

    # Custom JSON serializer for numpy types
    class NpEncoder(json.JSONEncoder):
        def default(self, obj):
            if isinstance(obj, (np.bool_, bool)):
                return bool(obj)
            if isinstance(obj, (np.integer, int)):
                return int(obj)
            if isinstance(obj, (np.floating, float)):
                return float(obj)
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            return super().default(obj)

    # Save to JSON
    with open("orbital_debris_benchmark_results.json", "w") as f:
        json.dump(results, f, indent=2, cls=NpEncoder)

    print("Successfully saved benchmark results to orbital_debris_benchmark_results.json")
    return results


if __name__ == "__main__":
    run_benchmark()
