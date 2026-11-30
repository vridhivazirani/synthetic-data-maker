"""Data Quality Doctor: In-depth diagnostic scanner and self-healing automated repair engine."""
from __future__ import annotations

import copy
import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np


class DataQualityDoctor:
    """Diagnoses structural, statistical, and business rule anomalies and applies self-healing repairs."""

    def diagnose(self, records: List[Dict[str, Any]], schema: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Perform comprehensive health inspection of a dataset."""
        if not records:
            return {
                "overall_health_score": 100.0,
                "issues_count": 0,
                "critical_issues": 0,
                "warnings": 0,
                "issues": [],
            }

        issues: List[Dict[str, Any]] = []
        n_rows = len(records)
        columns = list(records[0].keys())

        # Map schema metadata if provided
        schema_lookup = {}
        if schema:
            for s in schema:
                schema_lookup[s.get("name")] = s

        # 1. Null / Missing Checks
        for col in columns:
            null_count = sum(1 for r in records if r.get(col) is None or str(r.get(col)).strip() in ("", "None", "null", "NaN"))
            if null_count > 0:
                pct = round((null_count / n_rows) * 100, 1)
                severity = "critical" if pct > 10.0 else "warning"
                issues.append({
                    "id": f"null_{col}",
                    "test_name": "Completeness Check",
                    "column": col,
                    "severity": severity,
                    "affected_rows_count": null_count,
                    "affected_percentage": pct,
                    "description": f"Column '{col}' has {null_count} null or empty values ({pct}%).",
                    "actual_value": f"{pct}% missing",
                    "expected_value": "0% missing",
                    "suggested_repair": "impute_default",
                })

        # 2. Outlier & Statistical Distribution Checks (Numeric columns)
        for col in columns:
            nums = [float(r[col]) for r in records if r.get(col) is not None and isinstance(r.get(col), (int, float))]
            if len(nums) > 10:
                q25, q75 = np.percentile(nums, [25, 75])
                iqr = q75 - q25
                lower_fence = q25 - 2.5 * iqr
                upper_fence = q75 + 2.5 * iqr

                outliers = [x for x in nums if x < lower_fence or x > upper_fence]
                if len(outliers) > 0:
                    pct = round((len(outliers) / len(nums)) * 100, 1)
                    if pct > 1.0:
                        issues.append({
                            "id": f"outlier_{col}",
                            "test_name": "Statistical Extreme Outlier Check",
                            "column": col,
                            "severity": "warning",
                            "affected_rows_count": len(outliers),
                            "affected_percentage": pct,
                            "description": f"Column '{col}' contains {len(outliers)} extreme values outside IQR bounds [{round(lower_fence, 2)}, {round(upper_fence, 2)}].",
                            "actual_value": f"Max: {round(max(outliers), 2)}, Min: {round(min(outliers), 2)}",
                            "expected_value": f"Within [{round(lower_fence, 2)}, {round(upper_fence, 2)}]",
                            "suggested_repair": "clamp_bounds",
                            "bounds": {"lower": round(lower_fence, 2), "upper": round(upper_fence, 2)},
                        })

                # Zero variance check
                if np.std(nums) < 1e-6:
                    issues.append({
                        "id": f"zero_variance_{col}",
                        "test_name": "Entropy & Variance Check",
                        "column": col,
                        "severity": "warning",
                        "affected_rows_count": n_rows,
                        "affected_percentage": 100.0,
                        "description": f"Column '{col}' exhibits zero variance; all values are identical ({nums[0]}).",
                        "actual_value": "Variance = 0",
                        "expected_value": "Variance > 0",
                        "suggested_repair": "inject_variance",
                    })

        # 3. Domain & Physical Semantic Inconsistencies
        for col in columns:
            col_lower = col.lower()
            # Negative values check on naturally positive entities
            if any(term in col_lower for term in ["price", "cost", "salary", "income", "revenue", "wage", "age", "distance", "altitude", "duration", "count", "amount"]):
                negative_vals = [r.get(col) for r in records if isinstance(r.get(col), (int, float)) and r[col] < 0]
                if len(negative_vals) > 0:
                    issues.append({
                        "id": f"negative_domain_{col}",
                        "test_name": "Physical Reality & Non-Negativity Check",
                        "column": col,
                        "severity": "critical",
                        "affected_rows_count": len(negative_vals),
                        "affected_percentage": round((len(negative_vals) / n_rows) * 100, 1),
                        "description": f"Column '{col}' has negative values which violate physical/domain boundaries.",
                        "actual_value": f"Min: {min(negative_vals)}",
                        "expected_value": ">= 0.0",
                        "suggested_repair": "enforce_non_negative",
                    })

            # Probability bounds check
            if any(term in col_lower for term in ["prob", "probability", "risk", "rate_score"]):
                invalid_probs = [r.get(col) for r in records if isinstance(r.get(col), (int, float)) and (r[col] < 0.0 or r[col] > 1.0)]
                if len(invalid_probs) > 0:
                    issues.append({
                        "id": f"prob_bounds_{col}",
                        "test_name": "Probability Range Invariant [0.0, 1.0]",
                        "column": col,
                        "severity": "critical",
                        "affected_rows_count": len(invalid_probs),
                        "affected_percentage": round((len(invalid_probs) / n_rows) * 100, 1),
                        "description": f"Column '{col}' represents probability but has values outside the unit interval [0, 1].",
                        "actual_value": f"Sample: {invalid_probs[:2]}",
                        "expected_value": "0.0 <= x <= 1.0",
                        "suggested_repair": "clamp_probability",
                    })

        # Calculate health score
        critical_count = sum(1 for i in issues if i["severity"] == "critical")
        warning_count = sum(1 for i in issues if i["severity"] == "warning")

        penalty = (critical_count * 15.0) + (warning_count * 5.0)
        health_score = max(20.0, round(100.0 - penalty, 1))

        return {
            "overall_health_score": health_score,
            "issues_count": len(issues),
            "critical_issues": critical_count,
            "warnings": warning_count,
            "issues": issues,
        }

    def repair_dataset(
        self,
        records: List[Dict[str, Any]],
        schema: Optional[List[Dict[str, Any]]] = None,
        strategy: str = "auto",
    ) -> Dict[str, Any]:
        """Apply self-healing repairs to fix diagnosed issues."""
        initial_diagnosis = self.diagnose(records, schema)
        if not records or not initial_diagnosis["issues"]:
            return {
                "repaired_records": records,
                "repaired_records_count": len(records),
                "repairs_applied": [],
                "initial_health_score": initial_diagnosis["overall_health_score"],
                "final_health_score": initial_diagnosis["overall_health_score"],
                "health_gain": 0.0,
            }

        repaired = copy.deepcopy(records)
        repairs_applied = []

        # 1. Impute missing/null values
        for issue in initial_diagnosis["issues"]:
            col = issue["column"]
            if issue["suggested_repair"] == "impute_default":
                # Check column type from existing non-null values
                existing_vals = [r[col] for r in repaired if r.get(col) is not None and str(r.get(col)).strip() not in ("", "None", "null", "NaN")]
                if existing_vals:
                    if isinstance(existing_vals[0], (int, float)):
                        replacement = round(float(np.median(existing_vals)), 2)
                    else:
                        from collections import Counter
                        counts = Counter(str(v) for v in existing_vals)
                        replacement = counts.most_common(1)[0][0]
                else:
                    replacement = "UNKNOWN"

                fixed_count = 0
                for r in repaired:
                    if r.get(col) is None or str(r.get(col)).strip() in ("", "None", "null", "NaN"):
                        r[col] = replacement
                        fixed_count += 1

                repairs_applied.append({
                    "column": col,
                    "action": "Impute Missing Values",
                    "details": f"Imputed {fixed_count} missing values with median/mode default '{replacement}'.",
                })

            elif issue["suggested_repair"] == "enforce_non_negative":
                fixed_count = 0
                for r in repaired:
                    if isinstance(r.get(col), (int, float)) and r[col] < 0:
                        r[col] = abs(r[col])
                        fixed_count += 1
                repairs_applied.append({
                    "column": col,
                    "action": "Enforce Non-Negativity",
                    "details": f"Transformed {fixed_count} negative entries to positive values (absolute value).",
                })

            elif issue["suggested_repair"] == "clamp_probability":
                fixed_count = 0
                for r in repaired:
                    if isinstance(r.get(col), (int, float)):
                        if r[col] < 0.0:
                            r[col] = 0.0
                            fixed_count += 1
                        elif r[col] > 1.0:
                            r[col] = 1.0
                            fixed_count += 1
                repairs_applied.append({
                    "column": col,
                    "action": "Clamp Probability",
                    "details": f"Clamped {fixed_count} probability values into strictly valid [0.0, 1.0] interval.",
                })

            elif issue["suggested_repair"] == "clamp_bounds" and "bounds" in issue:
                lower = issue["bounds"]["lower"]
                upper = issue["bounds"]["upper"]
                fixed_count = 0
                for r in repaired:
                    if isinstance(r.get(col), (int, float)):
                        if r[col] < lower:
                            r[col] = lower
                            fixed_count += 1
                        elif r[col] > upper:
                            r[col] = upper
                            fixed_count += 1
                repairs_applied.append({
                    "column": col,
                    "action": "Clamp Extreme Outliers",
                    "details": f"Clamped {fixed_count} extreme values to valid statistical fences [{lower}, {upper}].",
                })

        final_diagnosis = self.diagnose(repaired, schema)
        health_gain = round(final_diagnosis["overall_health_score"] - initial_diagnosis["overall_health_score"], 1)

        return {
            "repaired_records": repaired,
            "repaired_records_count": len(repaired),
            "repairs_applied": repairs_applied,
            "initial_health_score": initial_diagnosis["overall_health_score"],
            "final_health_score": final_diagnosis["overall_health_score"],
            "health_gain": health_gain,
        }
