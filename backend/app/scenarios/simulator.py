"""Scenario Simulator for Counterfactual 'What-If' Stress Testing and Parameter Shifts."""
from __future__ import annotations

import copy
import math
from typing import Any, Dict, List, Optional
import numpy as np


class ScenarioSimulator:
    """Applies counterfactual perturbations and stress scenarios to datasets."""

    PRESET_SCENARIOS = {
        "space": {
            "solar_storm": {
                "name": "Geomagnetic Solar Storm Anomaly",
                "description": "Extreme solar activity: increases atmospheric drag, elevates radiation dosage by 250%, and destabilizes orbital decay.",
                "rules": [
                    {"column": "atmospheric_drag", "operation": "multiply", "value": 3.5, "min_val": 0.0},
                    {"column": "radiation_flux_rad_hr", "operation": "multiply", "value": 2.5, "min_val": 0.0},
                    {"column": "collision_risk_prob", "operation": "multiply", "value": 1.8, "max_val": 0.99},
                    {"column": "debris_size_meters", "operation": "multiply", "value": 1.0},
                ],
            },
            "satellite_constellation_surge": {
                "name": "Mega-Constellation Orbital Congestion",
                "description": "Mass launch of LEO constellations: triples orbital density and quadruples conjunction alerts.",
                "rules": [
                    {"column": "collision_risk_prob", "operation": "multiply", "value": 3.2, "max_val": 0.999},
                    {"column": "velocity_km_s", "operation": "multiply", "value": 1.02},
                ],
            },
        },
        "healthcare": {
            "pandemic_surge": {
                "name": "Viral Pandemic Surge & ICU Saturation",
                "description": "Acute respiratory outbreak: extends length of stay, spikes readmission probability, and raises ICU admissions by 80%.",
                "rules": [
                    {"column": "length_of_stay_days", "operation": "multiply", "value": 1.7, "min_val": 1.0},
                    {"column": "total_cost_usd", "operation": "multiply", "value": 1.45},
                    {"column": "readmission_risk", "operation": "multiply", "value": 1.6, "max_val": 1.0},
                ],
            },
            "geriatric_aging_demographic": {
                "name": "Aging Population Shift",
                "description": "Demographic shift: ages patients up by 15 years and increases chronic condition comorbidity indices.",
                "rules": [
                    {"column": "patient_age", "operation": "add", "value": 15.0, "max_val": 105.0},
                    {"column": "charlson_comorbidity_index", "operation": "add", "value": 2.0},
                ],
            },
        },
        "ecommerce": {
            "black_friday_surge": {
                "name": "Black Friday Peak Traffic & Fraud Surge",
                "description": "Extreme shopping spike: transaction amounts double, discount rates increase, and fraudulent transactions surge by 4x.",
                "rules": [
                    {"column": "transaction_amount", "operation": "multiply", "value": 1.95},
                    {"column": "discount_rate", "operation": "multiply", "value": 1.5, "max_val": 0.8},
                    {"column": "fraud_score", "operation": "multiply", "value": 2.8, "max_val": 1.0},
                ],
            },
            "supply_chain_inflation": {
                "name": "Global Supply Chain Inflation",
                "description": "Global freight disruptions: unit product costs increase 30% and shipping delay durations double.",
                "rules": [
                    {"column": "unit_price", "operation": "multiply", "value": 1.30},
                    {"column": "shipping_delay_days", "operation": "add", "value": 5.0},
                ],
            },
        },
    }

    @classmethod
    def get_available_presets(cls) -> Dict[str, Any]:
        """Return available preset scenarios grouped by domain."""
        return cls.PRESET_SCENARIOS

    def simulate(
        self,
        records: List[Dict[str, Any]],
        scenario_rules: List[Dict[str, Any]],
        scenario_name: str = "Custom Stress Scenario",
        scenario_description: str = "Custom user-defined perturbation",
    ) -> Dict[str, Any]:
        """Apply rules to records and calculate before/after delta statistics."""
        if not records:
            return {
                "scenario_name": scenario_name,
                "scenario_description": scenario_description,
                "records_perturbed_count": 0,
                "perturbed_records": [],
                "delta_analysis": {},
            }

        perturbed = copy.deepcopy(records)
        delta_analysis = {}

        # Pre-compute baseline stats for numeric target columns
        target_cols = {r["column"] for r in scenario_rules if "column" in r}

        for col in target_cols:
            base_vals = [float(row[col]) for row in records if col in row and row[col] is not None and isinstance(row[col], (int, float))]
            if base_vals:
                delta_analysis[col] = {
                    "baseline_mean": round(float(np.mean(base_vals)), 3),
                    "baseline_std": round(float(np.std(base_vals)), 3),
                    "baseline_min": round(float(np.min(base_vals)), 3),
                    "baseline_max": round(float(np.max(base_vals)), 3),
                }

        # Apply perturbation rules
        for row in perturbed:
            for rule in scenario_rules:
                col = rule.get("column")
                op = rule.get("operation", "multiply")
                val = float(rule.get("value", 1.0))
                min_bound = rule.get("min_val")
                max_bound = rule.get("max_val")

                if col in row and row[col] is not None and isinstance(row[col], (int, float)):
                    curr = float(row[col])
                    if op == "multiply":
                        new_val = curr * val
                    elif op == "add":
                        new_val = curr + val
                    elif op == "replace":
                        new_val = val
                    else:
                        new_val = curr

                    if min_bound is not None:
                        new_val = max(float(min_bound), new_val)
                    if max_bound is not None:
                        new_val = min(float(max_bound), new_val)

                    # Retain int if originally int
                    if isinstance(row[col], int) and op != "multiply":
                        row[col] = int(round(new_val))
                    else:
                        row[col] = round(new_val, 3)

        # Compute scenario stats & deltas
        for col in delta_analysis:
            scenario_vals = [float(row[col]) for row in perturbed if col in row and row[col] is not None and isinstance(row[col], (int, float))]
            if scenario_vals:
                s_mean = float(np.mean(scenario_vals))
                s_std = float(np.std(scenario_vals))
                b_mean = delta_analysis[col]["baseline_mean"]

                pct_shift = round(((s_mean - b_mean) / b_mean) * 100, 2) if b_mean != 0 else 0.0

                delta_analysis[col].update({
                    "scenario_mean": round(s_mean, 3),
                    "scenario_std": round(s_std, 3),
                    "scenario_min": round(float(np.min(scenario_vals)), 3),
                    "scenario_max": round(float(np.max(scenario_vals)), 3),
                    "percentage_change": pct_shift,
                    "absolute_delta": round(s_mean - b_mean, 3),
                })

        return {
            "scenario_name": scenario_name,
            "scenario_description": scenario_description,
            "records_perturbed_count": len(perturbed),
            "perturbed_records": perturbed,
            "delta_analysis": delta_analysis,
        }
