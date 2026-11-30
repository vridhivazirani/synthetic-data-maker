"""Autonomous Feedback Improvement Loop for Synthetic Data Generation.

Orchestrates iterative generation -> independent 6-layer validation -> failure diagnosis
-> parameter adaptation -> re-generation until quality converges to research standards.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from backend.app.generators.reference_generator import ReferenceBasedGenerator
from backend.app.validators.independent_validator import IndependentValidator


class GenerationImprovementLoop:
    """Iterative feedback optimizer between generation and validation engines."""

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.validator = IndependentValidator(random_state=random_state)

    def run_optimization_loop(
        self,
        reference_df: pd.DataFrame,
        target_rows: int,
        domain: Optional[str] = "orbital_debris",
        target_col: Optional[str] = None,
        max_iterations: int = 3,
        target_score: float = 95.0,
        initial_params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute iterative generation-validation improvement loop."""
        iteration_history: List[Dict[str, Any]] = []

        # Initial tunable generation hyperparameters
        current_params = {
            "method": "mixed_copula",
            "enforce_physics": True,
            "jitter_ratio": 0.015,
            "correlation_damping": 1.0,
            "dp_mode": False,
        }
        if initial_params:
            current_params.update(initial_params)

        best_score = -1.0
        best_df: Optional[pd.DataFrame] = None
        best_validation: Optional[Dict[str, Any]] = None
        converged = False

        generator = ReferenceBasedGenerator(seed=self.random_state)

        for iteration in range(1, max_iterations + 1):
            # 1. Generate candidate synthetic dataset
            synth_df = generator.generate_from_reference(
                reference_df=reference_df,
                target_rows=target_rows,
                method=current_params["method"],
                enforce_physics=current_params["enforce_physics"],
                jitter_ratio=current_params.get("jitter_ratio", 0.015),
                correlation_damping=current_params.get("correlation_damping", 1.0),
                dp_mode=current_params.get("dp_mode", False),
            )

            # 2. Run independent 6-layer validation
            val_results = self.validator.validate(
                synthetic_df=synth_df,
                reference_df=reference_df,
                domain=domain,
                target_col=target_col,
            )

            current_score = val_results["overall_score"]
            l1_score = val_results["layer1_structural"]["score"]
            l2_score = val_results["layer2_statistical"]["score"]
            l3_score = val_results["layer3_relationships"]["score"]
            l4_score = val_results["layer4_domain_physics"]["score"]
            l5_score = val_results["layer5_privacy"]["score"]
            l6_score = val_results["layer6_ml_utility"]["score"]

            # 3. Diagnose deficiencies
            deficiencies = []
            if not val_results["layer1_structural"]["passed"]:
                deficiencies.append(f"Structural issues: {val_results['layer1_structural']['duplicate_records']} duplicates, nulls: {val_results['layer1_structural']['total_nulls']}")
            if not val_results["layer2_statistical"]["passed"]:
                deficiencies.append(f"Distribution drift: KS pass rate {val_results['layer2_statistical'].get('ks_passed_rate', 0)}%")
            corr_err = val_results["layer3_relationships"].get("mixed_association_mae", val_results["layer3_relationships"].get("mean_absolute_correlation_error", 0.0))
            if not val_results["layer3_relationships"]["passed"]:
                deficiencies.append(f"Correlation drift: MAE {corr_err}")
            if not val_results["layer4_domain_physics"]["passed"]:
                deficiencies.append(f"Physics invariant breach: {val_results['layer4_domain_physics'].get('invalid_records_count', 0)} invalid records")
            if not val_results["layer5_privacy"]["passed"]:
                deficiencies.append(f"Privacy disclosure: {val_results['layer5_privacy'].get('exact_overlap_pct', 0)}% exact training copies, min DCR: {val_results['layer5_privacy'].get('min_nearest_neighbor_distance')}")
            if not val_results["layer6_ml_utility"]["passed"]:
                deficiencies.append(f"ML utility drop: ratio {val_results['layer6_ml_utility'].get('utility_ratio', 0)}")

            if not deficiencies:
                deficiencies.append("No significant deficiencies detected. Quality meets target specifications.")

            # Record best result
            if current_score > best_score:
                best_score = current_score
                best_df = synth_df.copy()
                best_validation = copy.deepcopy(val_results)

            # Determine parameter adaptation for next iteration
            next_params = copy.deepcopy(current_params)
            adaptations = []

            # Privacy adaptation: increase jitter if near duplicate or overlap
            if val_results["layer5_privacy"].get("exact_overlap_pct", 0) > 0 or not val_results["layer5_privacy"]["passed"]:
                next_params["jitter_ratio"] = min(0.05, current_params.get("jitter_ratio", 0.015) + 0.01)
                adaptations.append(f"Increased differential jitter ratio to {next_params['jitter_ratio']} to prevent training memorization.")

            # Physics adaptation: enforce invariants
            if not val_results["layer4_domain_physics"]["passed"]:
                next_params["enforce_physics"] = True
                adaptations.append("Strictly enforced astrodynamic physics invariants projection.")

            # Association adaptation: regularize correlation damping
            if corr_err > 0.08:
                next_params["method"] = "mixed_copula"
                next_params["correlation_damping"] = max(0.85, current_params.get("correlation_damping", 1.0) * 0.95)
                adaptations.append(f"Applied Spearman rank copula re-weighting with eigenvalue damping factor {next_params['correlation_damping']:.2f}.")

            if not adaptations:
                adaptations.append("Parameters optimal; no adaptation required.")

            # Log this iteration
            iteration_entry = {
                "iteration": iteration,
                "parameters_applied": copy.deepcopy(current_params),
                "overall_score": current_score,
                "grade": val_results["grade"],
                "layer_scores": {
                    "layer1_structural": l1_score,
                    "layer2_statistical": l2_score,
                    "layer3_relationships": l3_score,
                    "layer4_domain_physics": l4_score,
                    "layer5_privacy": l5_score,
                    "layer6_ml_utility": l6_score,
                },
                "deficiencies_diagnosed": deficiencies,
                "adaptations_decided": adaptations,
            }
            iteration_history.append(iteration_entry)

            # Check convergence
            if current_score >= target_score and val_results["layer4_domain_physics"]["passed"] and val_results["layer5_privacy"]["passed"]:
                converged = True
                break

            current_params = next_params

        quality_gain = round(best_score - iteration_history[0]["overall_score"], 1)

        return {
            "convergence_status": "CONVERGED" if converged else "MAX_ITERATIONS_REACHED",
            "total_iterations": len(iteration_history),
            "initial_score": iteration_history[0]["overall_score"],
            "best_score": best_score,
            "quality_gain": quality_gain,
            "final_grade": best_validation["grade"] if best_validation else "A",
            "iteration_history": iteration_history,
            "best_validation": best_validation,
            "best_dataframe": best_df,
        }
