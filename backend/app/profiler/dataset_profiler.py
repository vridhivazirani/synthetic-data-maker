"""Intelligent Dataset Profiler: Autonomous mathematical analysis, correlation structures, and constraint discovery."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats


class DatasetProfiler:
    """Computes deterministic statistical profiles, correlation matrices, and functional relationships."""

    @classmethod
    def profile_dataset(cls, df: pd.DataFrame, dataset_name: str = "Dataset") -> Dict[str, Any]:
        """Comprehensive profiling of tabular dataset."""
        n_rows, n_cols = df.shape
        numerical_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        categorical_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]

        # 1. Numerical Statistics
        num_stats = {}
        for col in numerical_cols:
            s = df[col].dropna()
            if len(s) > 0:
                mean_val = float(s.mean())
                std_val = float(s.std()) if len(s) > 1 else 0.0
                var_val = float(s.var()) if len(s) > 1 else 0.0
                q25, q50, q75 = [float(x) for x in np.percentile(s, [25, 50, 75])]
                if std_val < 1e-7:
                    skew_val = 0.0
                    kurt_val = 0.0
                else:
                    try:
                        skew_val = float(stats.skew(s)) if len(s) > 2 else 0.0
                    except Exception:
                        skew_val = 0.0
                    try:
                        kurt_val = float(stats.kurtosis(s)) if len(s) > 3 else 0.0
                    except Exception:
                        kurt_val = 0.0
                    if math.isnan(skew_val):
                        skew_val = 0.0
                    if math.isnan(kurt_val):
                        kurt_val = 0.0

                num_stats[str(col)] = {
                    "count": int(len(s)),
                    "mean": round(mean_val, 4),
                    "std": round(std_val, 4),
                    "variance": round(var_val, 4),
                    "min": round(float(s.min()), 4),
                    "max": round(float(s.max()), 4),
                    "q25": round(q25, 4),
                    "median": round(q50, 4),
                    "q75": round(q75, 4),
                    "skewness": round(skew_val, 4),
                    "kurtosis": round(kurt_val, 4),
                    "is_constant": std_val < 1e-7,
                }

        # 2. Categorical Statistics
        cat_stats = {}
        for col in categorical_cols:
            s = df[col].dropna().astype(str)
            if len(s) > 0:
                counts = s.value_counts()
                top_categories = counts.head(10).to_dict()
                mode_val = counts.index[0] if len(counts) > 0 else "N/A"
                mode_freq = int(counts.iloc[0]) if len(counts) > 0 else 0

                # Compute Shannon entropy
                probs = counts / len(s)
                entropy = float(-np.sum(probs * np.log2(probs + 1e-12)))

                cat_stats[str(col)] = {
                    "count": int(len(s)),
                    "unique_count": int(s.nunique()),
                    "mode": mode_val,
                    "mode_frequency": mode_freq,
                    "mode_ratio": round(mode_freq / len(s), 4),
                    "shannon_entropy": round(entropy, 4),
                    "distribution": {str(k): int(v) for k, v in top_categories.items()},
                    "is_constant": s.nunique() <= 1,
                }

        # 3. Constant and Redundant Features
        constant_columns = []
        for col in df.columns:
            if df[col].nunique(dropna=False) <= 1:
                constant_columns.append(str(col))

        # 4. Correlation Analysis
        correlation_matrix = {}
        high_correlations = []
        if len(numerical_cols) >= 2:
            num_df = df[numerical_cols].dropna()
            if len(num_df) > 2:
                corr = num_df.corr(method="pearson").fillna(0.0).round(4)
                correlation_matrix = corr.to_dict()

                # Find pairwise correlations |r| > 0.70
                for i in range(len(numerical_cols)):
                    for j in range(i + 1, len(numerical_cols)):
                        col1 = numerical_cols[i]
                        col2 = numerical_cols[j]
                        r_val = float(corr.loc[col1, col2]) if col1 in corr.index and col2 in corr.columns else 0.0
                        if not math.isnan(r_val) and abs(r_val) >= 0.70:
                            high_correlations.append({
                                "column_a": str(col1),
                                "column_b": str(col2),
                                "pearson_r": round(r_val, 4),
                                "strength": "Strong Positive" if r_val > 0.85 else ("Strong Negative" if r_val < -0.85 else "Moderate"),
                            })

        # 5. Potential Target Variable Identification
        potential_targets = cls._detect_potential_targets(df)

        # 6. Functional Dependencies
        functional_deps = cls._detect_functional_dependencies(df, high_correlations)

        # 7. Generate Human-Readable Profile
        readable_summary = cls._generate_markdown_summary(
            dataset_name=dataset_name,
            n_rows=n_rows,
            n_cols=n_cols,
            num_stats=num_stats,
            cat_stats=cat_stats,
            constant_cols=constant_columns,
            high_corrs=high_correlations,
            potential_targets=potential_targets,
        )

        return {
            "dataset_name": dataset_name,
            "record_count": n_rows,
            "column_count": n_cols,
            "numerical_columns": [str(c) for c in numerical_cols],
            "categorical_columns": [str(c) for c in categorical_cols],
            "constant_columns": constant_columns,
            "numerical_profiles": num_stats,
            "categorical_profiles": cat_stats,
            "correlation_matrix": correlation_matrix,
            "high_correlations": high_correlations,
            "functional_dependencies": functional_deps,
            "potential_targets": potential_targets,
            "markdown_summary": readable_summary,
        }

    @staticmethod
    def _detect_potential_targets(df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Identify prospective label or predictand columns using name semantics and entropy."""
        candidates = []
        n_rows = len(df)
        target_keywords = ["target", "label", "category", "risk", "status", "outcome", "class", "churn", "fraud", "anomaly"]

        for col in df.columns:
            col_lower = str(col).lower()
            score = 0.0
            task_type = "classification"

            # Check keyword match
            if any(kw in col_lower for kw in target_keywords):
                score += 0.50

            # Check if categorical or low-cardinality
            n_unique = df[col].nunique(dropna=True)
            if not pd.api.types.is_numeric_dtype(df[col]):
                if 2 <= n_unique <= 10:
                    score += 0.40
                    task_type = "classification"
            else:
                if 2 <= n_unique <= 6:
                    score += 0.35
                    task_type = "classification"
                else:
                    task_type = "regression"
                    # End of dataset heuristic
                    if col == df.columns[-1]:
                        score += 0.20

            if score >= 0.40:
                candidates.append({
                    "column": str(col),
                    "confidence_score": round(score, 2),
                    "suggested_task": task_type,
                    "unique_values_count": n_unique,
                })

        candidates.sort(key=lambda x: x["confidence_score"], reverse=True)
        return candidates

    @staticmethod
    def _detect_functional_dependencies(df: pd.DataFrame, high_corrs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Detect deterministic and linear or polynomial functional couplings."""
        deps = []
        for pair in high_corrs:
            col_a = pair["column_a"]
            col_b = pair["column_b"]
            r = pair["pearson_r"]

            # Linear slope and intercept
            s_a = df[col_a].dropna()
            s_b = df[col_b].dropna()
            common_idx = s_a.index.intersection(s_b.index)
            if len(common_idx) > 10 and abs(r) >= 0.95:
                x = s_a.loc[common_idx].values
                y = s_b.loc[common_idx].values
                slope, intercept, r_val, p_val, std_err = stats.linregress(x, y)
                deps.append({
                    "independent_column": col_a,
                    "dependent_column": col_b,
                    "relationship_type": "Strict Linear" if abs(r) > 0.99 else "Strong Linear Coupling",
                    "formula": f"{col_b} ≈ {round(slope, 4)} * {col_a} + {round(intercept, 4)}",
                    "r_squared": round(float(r_val ** 2), 4),
                    "p_value": float(p_val),
                })
        return deps

    @staticmethod
    def _generate_markdown_summary(
        dataset_name: str,
        n_rows: int,
        n_cols: int,
        num_stats: Dict[str, Any],
        cat_stats: Dict[str, Any],
        constant_cols: List[str],
        high_corrs: List[Dict[str, Any]],
        potential_targets: List[Dict[str, Any]],
    ) -> str:
        """Render rigorous human-readable dataset profile."""
        lines = [
            f"# Dataset Profile: {dataset_name}",
            f"**Total Records:** {n_rows:,} | **Total Features:** {n_cols} | **Numerical Features:** {len(num_stats)} | **Categorical Features:** {len(cat_stats)}",
            "",
            "## 1. Feature Distribution Summary",
            "| Column | Type | Mean / Mode | Std / Unique | Min [Q25, Q75] Max | Skewness |",
            "|--------|------|-------------|--------------|--------------------|----------|",
        ]

        for col, s in num_stats.items():
            lines.append(
                f"| `{col}` | Float/Int | {s['mean']} | {s['std']} | {s['min']} [{s['q25']}, {s['q75']}] {s['max']} | {s['skewness']} |"
            )

        for col, s in cat_stats.items():
            lines.append(
                f"| `{col}` | Categorical | {s['mode']} ({s['mode_ratio']*100:.1f}%) | {s['unique_count']} unique | Shannon Entropy: {s['shannon_entropy']} | - |"
            )

        if constant_cols:
            lines.extend([
                "",
                "## 2. Constant & Zero-Variance Columns",
                f"The following {len(constant_cols)} features contain identical values across all records: " + ", ".join(f"`{c}`" for c in constant_cols),
            ])

        if high_corrs:
            lines.extend([
                "",
                "## 3. High Correlation & Multicollinearity",
                "| Feature A | Feature B | Pearson r | Strength |",
                "|-----------|-----------|-----------|----------|",
            ])
            for hc in high_corrs:
                lines.append(f"| `{hc['column_a']}` | `{hc['column_b']}` | {hc['pearson_r']} | {hc['strength']} |")

        if potential_targets:
            lines.extend([
                "",
                "## 4. Candidate Target Variables (ML Task Prediction)",
                "| Column | Suggested Task | Confidence | Unique Classes |",
                "|--------|----------------|------------|----------------|",
            ])
            for pt in potential_targets:
                lines.append(f"| `{pt['column']}` | {pt['suggested_task'].capitalize()} | {pt['confidence_score']*100:.0f}% | {pt['unique_values_count']} |")

        return "\n".join(lines)
