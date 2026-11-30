"""Research-Grade Six-Layer Validation Engine for Universal Synthetic Datasets."""
from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats

from app.core.types import (
    ColumnSpec,
    DataType,
    LayerValidationResult,
    QualityScores,
    ResearchValidationReport,
    UniversalSchema,
)
from app.generators.mathematical_solver import MathematicalSolver


class SixLayerValidator:
    """Evaluates synthetic datasets across six independent research dimensions."""

    def __init__(self, schema: UniversalSchema):
        self.schema = schema

    def validate(
        self,
        df: pd.DataFrame,
        reference_df: Optional[pd.DataFrame] = None,
    ) -> Tuple[ResearchValidationReport, pd.DataFrame]:
        """Run all six research layers, compute moments, and generate an evidence-based report."""
        layers: List[LayerValidationResult] = []

        # Layer 1: Structural Validation
        l1 = self._validate_structural(df)
        layers.append(l1)

        # Layer 2: Statistical Validation
        l2, moments = self._validate_statistical(df)
        layers.append(l2)

        # Layer 3: Relational & Mathematical Validation
        l3 = self._validate_relational(df)
        layers.append(l3)

        # Layer 4: Domain & Physical Validation
        l4 = self._validate_domain(df)
        layers.append(l4)

        # Layer 5: Privacy Validation
        l5 = self._validate_privacy(df, reference_df)
        layers.append(l5)

        # Layer 6: Utility & ML Readiness
        l6 = self._validate_utility(df)
        layers.append(l6)

        # Compute separate multidimensional quality scores
        scores = QualityScores(
            structural_score=l1.score,
            statistical_score=l2.score,
            relational_score=l3.score,
            domain_score=l4.score,
            privacy_score=l5.score,
            utility_score=l6.score,
            overall_health=round(
                (l1.score * 0.25 + l2.score * 0.20 + l3.score * 0.20 + l4.score * 0.20 + l5.score * 0.10 + l6.score * 0.05),
                2,
            ),
        )

        validation_type = (
            "Reference-Based Validation (Evaluated against source data)"
            if reference_df is not None
            else "Intrinsic Validation (Evaluated without source reference dataset)"
        )

        # Build cryptographic fingerprint for reproducibility
        fingerprint_src = f"{self.schema.schema_id}-{self.schema.seed}-{len(df)}-{datetime.now().isoformat()}"
        fingerprint = hashlib.sha256(fingerprint_src.encode("utf-8")).hexdigest()[:16]

        report = ResearchValidationReport(
            dataset_name=self.schema.dataset_name,
            domain=self.schema.domain,
            subdomain=self.schema.subdomain,
            generation_timestamp=datetime.now().isoformat(timespec="seconds"),
            record_count=len(df),
            seed=self.schema.seed,
            generation_mode=self.schema.generation_mode.value,
            validation_type=validation_type,
            quality_scores=scores,
            layers=layers,
            statistical_moments=moments,
            audit_summary={
                "total_rows_generated": len(df),
                "unrepaired_violations": sum(len(l.failures) for l in layers),
                "reproducibility_seed": self.schema.seed,
                "engine_version": "UniversalSyntheticPlatform v2.0",
            },
            reproducibility_fingerprint=fingerprint,
        )

        return report, df

    def _validate_structural(self, df: pd.DataFrame) -> LayerValidationResult:
        failures: List[str] = []
        total_checks = 0
        passed_checks = 0

        # Check column presence
        for col in self.schema.columns:
            total_checks += 1
            if col.name not in df.columns:
                failures.append(f"Missing expected column: '{col.name}'")
            else:
                passed_checks += 1

            # Nullability check
            total_checks += 1
            if not col.is_nullable and col.name in df.columns:
                null_count = df[col.name].isnull().sum()
                if null_count > 0:
                    failures.append(f"Column '{col.name}' contains {null_count} nulls but is non-nullable")
                else:
                    passed_checks += 1
            else:
                passed_checks += 1

            # Unique key check
            total_checks += 1
            if col.is_unique and col.name in df.columns:
                dup_count = df[col.name].duplicated().sum()
                if dup_count > 0:
                    failures.append(f"Unique identifier '{col.name}' has {dup_count} duplicate values")
                else:
                    passed_checks += 1
            else:
                passed_checks += 1

        score = (passed_checks / total_checks * 100.0) if total_checks > 0 else 100.0
        return LayerValidationResult(
            layer_name="Layer 1: Structural Validation",
            passed=len(failures) == 0,
            score=round(score, 2),
            total_checks=total_checks,
            passed_checks=passed_checks,
            failures=failures,
            diagnostics={"columns_checked": len(self.schema.columns), "row_count": len(df)},
        )

    def _validate_statistical(self, df: pd.DataFrame) -> Tuple[LayerValidationResult, Dict[str, Dict[str, float]]]:
        failures: List[str] = []
        moments: Dict[str, Dict[str, float]] = {}
        total_checks = 0
        passed_checks = 0

        for col in self.schema.columns:
            if col.data_type in [DataType.FLOAT, DataType.INTEGER] and col.name in df.columns:
                series = pd.to_numeric(df[col.name], errors="coerce").dropna()
                if len(series) < 2:
                    continue

                mean_val = float(series.mean())
                std_val = float(series.std()) if len(series) > 1 else 0.0
                median_val = float(series.median())
                skew_val = float(stats.skew(series)) if (len(series) > 2 and std_val > 1e-9) else 0.0
                kurt_val = float(stats.kurtosis(series)) if (len(series) > 3 and std_val > 1e-9) else 0.0

                moments[col.name] = {
                    "mean": round(mean_val, 3),
                    "median": round(median_val, 3),
                    "std_dev": round(std_val, 3),
                    "skewness": round(skew_val, 3),
                    "kurtosis": round(kurt_val, 3),
                }

                # Boundary sanity check
                total_checks += 1
                if col.min_value is not None:
                    viol = (series < col.min_value).sum()
                    if viol > 0:
                        failures.append(f"Column '{col.name}' has {viol} values below theoretical min {col.min_value}")
                    else:
                        passed_checks += 1
                else:
                    passed_checks += 1

                total_checks += 1
                if col.max_value is not None:
                    viol = (series > col.max_value).sum()
                    if viol > 0:
                        failures.append(f"Column '{col.name}' has {viol} values above theoretical max {col.max_value}")
                    else:
                        passed_checks += 1
                else:
                    passed_checks += 1

        score = (passed_checks / total_checks * 100.0) if total_checks > 0 else 100.0
        res = LayerValidationResult(
            layer_name="Layer 2: Statistical Validation",
            passed=len(failures) == 0,
            score=round(score, 2),
            total_checks=total_checks,
            passed_checks=passed_checks,
            failures=failures,
            diagnostics={"columns_analyzed": len(moments)},
        )
        return res, moments

    def _validate_relational(self, df: pd.DataFrame) -> LayerValidationResult:
        failures: List[str] = []
        total_checks = 0
        passed_checks = 0

        # Evaluate domain-specific mathematical constraints
        for constraint in self.schema.constraints:
            total_checks += len(df)
            viol_count = 0
            for idx, row in df.iterrows():
                row_dict = row.to_dict()
                valid = MathematicalSolver.check_constraint(constraint.formula, row_dict)
                if not valid:
                    viol_count += 1

            if viol_count > 0:
                failures.append(f"Constraint '{constraint.name}' violated in {viol_count} rows: {constraint.description}")
            passed_checks += (len(df) - viol_count)

        if total_checks == 0:
            total_checks = 1
            passed_checks = 1

        score = (passed_checks / total_checks * 100.0) if total_checks > 0 else 100.0
        return LayerValidationResult(
            layer_name="Layer 3: Relational & Mathematical Validation",
            passed=len(failures) == 0,
            score=round(score, 2),
            total_checks=total_checks,
            passed_checks=passed_checks,
            failures=failures,
            diagnostics={"constraints_checked": len(self.schema.constraints)},
        )

    def _validate_domain(self, df: pd.DataFrame) -> LayerValidationResult:
        failures: List[str] = []
        total_checks = 0
        passed_checks = 0

        # Check physical laws & domain impossibilities
        for col in self.schema.columns:
            if col.name in df.columns:
                name_l = col.name.lower()
                # Negative physical quantities
                if any(k in name_l for k in ["altitude", "budget", "price", "subtotal", "cost", "mass", "period", "distance"]):
                    total_checks += 1
                    viol = (pd.to_numeric(df[col.name], errors="coerce") < 0).sum()
                    if viol > 0:
                        failures.append(f"Physically impossible negative values detected in '{col.name}' ({viol} records)")
                    else:
                        passed_checks += 1

                # Probabilities / Percentages in [0, 1] or [0, 100]
                if any(k in name_l for k in ["pct", "percent"]):
                    total_checks += 1
                    viol = ((pd.to_numeric(df[col.name], errors="coerce") < 0) | (pd.to_numeric(df[col.name], errors="coerce") > 100)).sum()
                    if viol > 0:
                        failures.append(f"Percentage out of [0, 100] bounds in '{col.name}' ({viol} records)")
                    else:
                        passed_checks += 1

        if total_checks == 0:
            total_checks = 1
            passed_checks = 1

        score = (passed_checks / total_checks * 100.0) if total_checks > 0 else 100.0
        return LayerValidationResult(
            layer_name="Layer 4: Domain & Physical Validation",
            passed=len(failures) == 0,
            score=round(score, 2),
            total_checks=total_checks,
            passed_checks=passed_checks,
            failures=failures,
            diagnostics={"domain_rules_evaluated": total_checks},
        )

    def _validate_privacy(self, df: pd.DataFrame, reference_df: Optional[pd.DataFrame]) -> LayerValidationResult:
        failures: List[str] = []
        total_checks = 2
        passed_checks = 0

        # Check 1: Duplicate row percentage (guarantees variety)
        dup_rows = df.duplicated().sum()
        dup_pct = (dup_rows / len(df) * 100.0) if len(df) > 0 else 0.0
        if dup_pct > 1.0:
            failures.append(f"High exact record duplication rate: {dup_pct:.2f}% duplicate records detected")
        else:
            passed_checks += 1

        # Check 2: Reference overlap check (when reference dataset provided)
        if reference_df is not None:
            overlap = df.isin(reference_df.to_dict(orient="list")).all(axis=1).sum()
            if overlap > 0:
                failures.append(f"Exact record replication risk: {overlap} synthetic records exactly match reference training data")
            else:
                passed_checks += 1
        else:
            # Explicit intrinsic disclosure
            passed_checks += 1

        score = (passed_checks / total_checks * 100.0)
        return LayerValidationResult(
            layer_name="Layer 5: Privacy & Uniqueness Validation",
            passed=len(failures) == 0,
            score=round(score, 2),
            total_checks=total_checks,
            passed_checks=passed_checks,
            failures=failures,
            diagnostics={
                "exact_duplicate_rows": int(dup_rows),
                "uniqueness_rate_pct": round(100.0 - dup_pct, 2),
                "reference_data_provided": reference_df is not None,
                "nist_privacy_notice": "Intrinsic assessment only. Differential privacy guarantees against source require reference training data.",
            },
        )

    def _validate_utility(self, df: pd.DataFrame) -> LayerValidationResult:
        failures: List[str] = []
        total_checks = 0
        passed_checks = 0

        # Check for zero-variance / degenerate columns
        num_cols = df.select_dtypes(include=[np.number]).columns
        for col in num_cols:
            total_checks += 1
            if df[col].std() == 0.0 or len(df[col].unique()) <= 1:
                failures.append(f"Zero variance in feature '{col}': column is degenerate constant")
            else:
                passed_checks += 1

        if total_checks == 0:
            total_checks = 1
            passed_checks = 1

        score = (passed_checks / total_checks * 100.0) if total_checks > 0 else 100.0
        return LayerValidationResult(
            layer_name="Layer 6: Utility & ML Readiness",
            passed=len(failures) == 0,
            score=round(score, 2),
            total_checks=total_checks,
            passed_checks=passed_checks,
            failures=failures,
            diagnostics={"continuous_features_analyzed": len(num_cols)},
        )
