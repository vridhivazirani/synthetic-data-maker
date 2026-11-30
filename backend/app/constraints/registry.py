"""Extensible Constraint Registry: Schema invariants, statistical bounds, and domain plugins."""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional
import numpy as np
import pandas as pd


class ConstraintRegistry:
    """Central registry for schema, statistical, and domain-specific validation constraints."""

    _domain_plugins: Dict[str, Any] = {}

    @classmethod
    def register_plugin(cls, domain_name: str, plugin_instance: Any):
        """Register a domain-specific validation plugin."""
        cls._domain_plugins[domain_name.lower()] = plugin_instance

    @classmethod
    def get_plugin(cls, domain_name: str) -> Optional[Any]:
        """Retrieve a registered domain plugin."""
        return cls._domain_plugins.get(domain_name.lower())

    @classmethod
    def list_registered_plugins(cls) -> List[str]:
        return list(cls._domain_plugins.keys())

    @staticmethod
    def validate_schema_constraints(df: pd.DataFrame, column_specs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate type bounds, non-negativity, ranges, and allowed categories."""
        violations = []
        n_rows = len(df)

        for col_spec in column_specs:
            col_name = col_spec.get("name")
            if col_name not in df.columns:
                violations.append({
                    "column": col_name,
                    "type": "Missing Column",
                    "severity": "CRITICAL",
                    "description": f"Mandatory column '{col_name}' missing from dataset.",
                })
                continue

            s = df[col_name]

            # Null check if not nullable
            if not col_spec.get("is_nullable", True):
                null_count = int(s.isnull().sum())
                if null_count > 0:
                    violations.append({
                        "column": col_name,
                        "type": "Null Invariant Breach",
                        "severity": "CRITICAL",
                        "count": null_count,
                        "description": f"Column '{col_name}' specifies is_nullable=False but contains {null_count} nulls.",
                    })

            # Range bounds for numeric
            if pd.api.types.is_numeric_dtype(s):
                min_bound = col_spec.get("min_value")
                max_bound = col_spec.get("max_value")

                if min_bound is not None:
                    out_min = int((s < min_bound).sum())
                    if out_min > 0:
                        violations.append({
                            "column": col_name,
                            "type": "Lower Bound Violation",
                            "severity": "WARNING",
                            "count": out_min,
                            "description": f"Column '{col_name}' has {out_min} records below min_value={min_bound}.",
                        })

                if max_bound is not None:
                    out_max = int((s > max_bound).sum())
                    if out_max > 0:
                        violations.append({
                            "column": col_name,
                            "type": "Upper Bound Violation",
                            "severity": "WARNING",
                            "count": out_max,
                            "description": f"Column '{col_name}' has {out_max} records exceeding max_value={max_bound}.",
                        })

            # Allowed categories
            allowed_cats = col_spec.get("categories")
            if allowed_cats and len(allowed_cats) > 0:
                invalid_cats = s.dropna()[~s.dropna().astype(str).isin([str(c) for c in allowed_cats])]
                if len(invalid_cats) > 0:
                    violations.append({
                        "column": col_name,
                        "type": "Disallowed Category",
                        "severity": "WARNING",
                        "count": len(invalid_cats),
                        "description": f"Column '{col_name}' has {len(invalid_cats)} entries outside allowed set: {allowed_cats}",
                    })

        return {
            "passed": len(violations) == 0,
            "violations_count": len(violations),
            "violations": violations,
        }
