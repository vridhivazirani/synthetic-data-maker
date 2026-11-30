"""Reference-Based Synthetic Data Generator: Mixed-Type Empirical Copulas, Heavy Tails, and Universal Generalization."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats

from backend.app.generators.mixed_type_engine import (
    MixedTypePreservationEngine,
    cramers_v,
    correlation_ratio,
    compute_mixed_association_matrix,
)
from backend.app.generators.universal_generator import UniversalGeneralizationGenerator


class ReferenceBasedGenerator:
    """Generates synthetic tabular datasets fitted on reference ground-truth distributions."""

    def __init__(self, seed: Optional[int] = 42):
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.mixed_engine = MixedTypePreservationEngine(random_state=seed if seed is not None else 42)
        self.universal_engine = UniversalGeneralizationGenerator(seed=seed if seed is not None else 42)

    def generate_from_reference(
        self,
        reference_df: pd.DataFrame,
        target_rows: int,
        method: str = "universal",
        enforce_physics: bool = True,
        preserve_missingness: bool = True,
        jitter_ratio: float = 0.015,
        correlation_damping: float = 1.0,
        dp_mode: bool = False,
        epsilon: float = 1.0,
        delta: float = 1e-5,
    ) -> pd.DataFrame:
        """Generate synthetic records honoring empirical distributions, mixed dependencies, and correlation structure."""
        if reference_df.empty:
            raise ValueError("Reference dataset cannot be empty.")

        n_target = max(1, target_rows)
        dp_budget = {"epsilon": epsilon, "delta": delta} if dp_mode else None

        if method in ("universal", "mixed_copula", "gaussian_copula"):
            # Universal generator automatically handles heavy tails, zero-inflation, mixed-types, and missingness
            df_out, _ = self.universal_engine.generate(
                reference_df=reference_df,
                target_rows=n_target,
                enforce_physics=enforce_physics,
                preserve_missingness=preserve_missingness,
                jitter_ratio=jitter_ratio,
                correlation_damping=correlation_damping,
                dp_budget=dp_budget,
            )
        else:
            # Statistical Bootstrap fallback
            synth_data: Dict[str, Any] = {}
            for col in reference_df.columns:
                if "id" in col.lower() and reference_df[col].nunique() == len(reference_df):
                    prefix = "SYNTH"
                    if "deb" in col.lower():
                        prefix = "DEB"
                    synth_data[col] = [f"{prefix}-{10000 + i}" for i in range(n_target)]
                elif pd.api.types.is_numeric_dtype(reference_df[col]):
                    col_vals = reference_df[col].dropna().values
                    if len(col_vals) == 0:
                        synth_data[col] = np.full(n_target, np.nan)
                    else:
                        idx_samples = self.rng.integers(0, len(col_vals), size=n_target)
                        bootstrap = col_vals[idx_samples].astype(float)
                        std = np.std(col_vals) or 1.0
                        jitter = self.rng.normal(0, jitter_ratio * std, size=n_target)
                        sampled = np.clip(bootstrap + jitter, np.min(col_vals), np.max(col_vals))
                        synth_data[col] = np.round(sampled, 4)
                else:
                    val_counts = reference_df[col].dropna().value_counts(normalize=True)
                    if len(val_counts) == 0:
                        synth_data[col] = np.full(n_target, np.nan)
                    else:
                        synth_data[col] = self.rng.choice(val_counts.index.tolist(), size=n_target, p=val_counts.values.tolist())
            df_out = pd.DataFrame(synth_data, columns=reference_df.columns)
            if enforce_physics:
                df_out = self._enforce_domain_physics(df_out)

        return df_out

    def _enforce_domain_physics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Enforce celestial mechanics and physical couplings if orbital attributes are present."""
        df_res = df.copy()

        if "altitude_km" in df_res.columns and "semi_major_axis_km" in df_res.columns:
            R_EARTH = 6378.137
            df_res["altitude_km"] = np.maximum(100.0, df_res["altitude_km"])
            df_res["semi_major_axis_km"] = np.round(R_EARTH + df_res["altitude_km"], 3)

        if "semi_major_axis_km" in df_res.columns and "orbital_period_min" in df_res.columns:
            MU_EARTH = 398600.4418
            a_km = df_res["semi_major_axis_km"].values
            t_min = (2 * math.pi * np.sqrt(np.maximum(100.0, a_km) ** 3 / MU_EARTH)) / 60.0
            if "eccentricity" in df_res.columns:
                df_res["eccentricity"] = np.clip(df_res["eccentricity"], 0.0, 0.99)
            df_res["orbital_period_min"] = np.round(t_min, 4)

        if "inclination_deg" in df_res.columns:
            df_res["inclination_deg"] = np.clip(df_res["inclination_deg"], 0.0, 180.0)

        if "radar_cross_section_m2" in df_res.columns:
            df_res["radar_cross_section_m2"] = np.maximum(0.0001, df_res["radar_cross_section_m2"])

        return df_res
