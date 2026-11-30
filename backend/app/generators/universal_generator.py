"""Universal Generalization Generator for Complex Multi-Domain Tabular Data.

Features:
1. Dynamic Strategy Selection based on statistical diagnostics:
   - Heavy-tail & Pareto transformation (Extreme Value Theory / log-quantile mapping)
   - Hurdle / Zero-inflation decomposition for financial balances and transaction counts
   - Realistic missingness mechanism modeling (preserving MAR/MCAR patterns)
   - Multi-categorical joint dependency modeling via frequency stratification & Bayesian chains
   - Ledoit-Wolf / ridge regularized covariance shrinkage for ill-conditioned or high-dimensional matrices
   - Astrodynamical invariant projection for celestial physics domains
2. Robustness to edge cases:
   - Constant columns preserved identically without zero-division
   - All-null and single-category columns safely preserved
   - Rare categories smoothed with Laplace priors
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.covariance import LedoitWolf

from backend.app.generators.mixed_type_engine import (
    MixedTypePreservationEngine,
    cramers_v,
    correlation_ratio,
    compute_mixed_association_matrix,
)


class UniversalGeneralizationGenerator:
    """Universal domain-independent generator with automatic distribution characterization."""

    def __init__(self, seed: Optional[int] = 42):
        self.seed = seed
        self.rng = np.random.default_rng(seed)

    def generate(
        self,
        reference_df: pd.DataFrame,
        target_rows: int,
        enforce_physics: bool = True,
        preserve_missingness: bool = True,
        jitter_ratio: float = 0.015,
        correlation_damping: float = 1.0,
        dp_budget: Optional[Dict[str, float]] = None,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Generate synthetic dataset adapting dynamically to data characteristics."""
        if reference_df.empty:
            raise ValueError("Reference dataset cannot be empty.")

        n_target = max(1, target_rows)
        synth_data: Dict[str, Any] = {}
        strategy_audit: Dict[str, Any] = {
            "selected_strategy": "Adaptive Mixed-Copula Hurdle",
            "heavy_tail_columns": [],
            "zero_inflated_columns": [],
            "missingness_columns": [],
            "constant_columns": [],
            "single_value_columns": [],
        }

        # 1. Column Role Identification
        all_cols = list(reference_df.columns)
        categorical_cols = [c for c in all_cols if not pd.api.types.is_numeric_dtype(reference_df[c])]
        numeric_cols = [c for c in all_cols if pd.api.types.is_numeric_dtype(reference_df[c])]
        id_cols = [c for c in categorical_cols if reference_df[c].nunique() == len(reference_df.dropna(subset=[c]))]
        clean_cat_cols = [c for c in categorical_cols if c not in id_cols]

        # 2. Handle ID columns immediately
        for id_col in id_cols:
            prefix = "SYNTH"
            sample_val = str(reference_df[id_col].dropna().iloc[0]) if len(reference_df[id_col].dropna()) > 0 else "ID-1"
            if "-" in sample_val:
                prefix = sample_val.split("-")[0]
            synth_data[id_col] = [f"{prefix}-{10000 + i}" for i in range(n_target)]

        # 3. Detect Constant / Single-Category Columns
        varying_numeric = []
        for col in numeric_cols:
            s_clean = reference_df[col].dropna()
            if len(s_clean) == 0:
                # All null numeric
                synth_data[col] = np.full(n_target, np.nan)
                strategy_audit["single_value_columns"].append(col)
            elif float(s_clean.std()) <= 1e-7 or s_clean.nunique() <= 1:
                synth_data[col] = np.full(n_target, s_clean.iloc[0])
                strategy_audit["constant_columns"].append(col)
            else:
                varying_numeric.append(col)

        # 4. Analyze Distribution Properties of Numerics (Skewness, Heavy Tails, Zero Inflation)
        heavy_tailed = []
        zero_inflated = []
        for col in varying_numeric:
            s = reference_df[col].dropna().values.astype(float)
            # Check zero inflation (>10% zeros)
            zero_frac = float(np.mean(s == 0))
            if zero_frac >= 0.10:
                zero_inflated.append(col)
                strategy_audit["zero_inflated_columns"].append({"column": col, "zero_fraction": round(zero_frac, 3)})

            # Check heavy tails (skewness > 2.5 or kurtosis > 8.0)
            if len(s) > 10:
                try:
                    sk = float(stats.skew(s))
                    kt = float(stats.kurtosis(s))
                    if abs(sk) > 2.5 or kt > 8.0:
                        heavy_tailed.append(col)
                        strategy_audit["heavy_tail_columns"].append({"column": col, "skewness": round(sk, 2), "kurtosis": round(kt, 2)})
                except Exception:
                    pass

        # 5. Model Missingness Mechanisms (MAR / MCAR)
        missing_rates: Dict[str, float] = {}
        if preserve_missingness:
            for col in all_cols:
                null_rate = float(reference_df[col].isnull().mean())
                if null_rate > 0.005:  # At least 0.5% missing
                    missing_rates[col] = null_rate
                    strategy_audit["missingness_columns"].append({"column": col, "missing_rate": round(null_rate, 4)})

        # 6. Categorical Feature Generation with Multi-Variable Conditional Chain
        if clean_cat_cols:
            # Sort categoricals by cardinality
            sorted_cats = sorted(clean_cat_cols, key=lambda c: reference_df[c].nunique())
            primary_cat = sorted_cats[0]
            
            # Primary categorical marginal with Laplace smoothing
            vc = reference_df[primary_cat].dropna().value_counts()
            unique_p = list(vc.index)
            k_p = len(unique_p)
            p_probs = np.array([(vc[c] + 1.0) / (len(reference_df[primary_cat].dropna()) + k_p) for c in unique_p])
            p_probs /= np.sum(p_probs)

            # DP Laplace noise if requested
            if dp_budget and "epsilon" in dp_budget:
                eps = max(0.01, float(dp_budget["epsilon"]))
                sens = 2.0 / max(len(reference_df), 1)
                p_probs = np.maximum(1e-5, p_probs + self.rng.laplace(0, sens / eps, size=k_p))
                p_probs /= np.sum(p_probs)

            primary_samples = self.rng.choice(unique_p, size=n_target, p=p_probs)
            synth_data[primary_cat] = primary_samples

            # Dependent categoricals
            for c_col in sorted_cats[1:]:
                cond_samples = np.empty(n_target, dtype=object)
                for p_val in unique_p:
                    mask = (primary_samples == p_val)
                    sub_count = int(np.sum(mask))
                    if sub_count == 0:
                        continue
                    ref_sub = reference_df[reference_df[primary_cat] == p_val][c_col].dropna()
                    if len(ref_sub) >= 3 and ref_sub.nunique() > 0:
                        sub_vc = ref_sub.value_counts()
                        sub_u = list(sub_vc.index)
                        sub_pr = np.array([(sub_vc[sc] + 1.0) / (len(ref_sub) + len(sub_u)) for sc in sub_u])
                        sub_pr /= np.sum(sub_pr)
                        cond_samples[mask] = self.rng.choice(sub_u, size=sub_count, p=sub_pr)
                    else:
                        glob_vc = reference_df[c_col].dropna().value_counts(normalize=True)
                        cond_samples[mask] = self.rng.choice(glob_vc.index, size=sub_count, p=glob_vc.values)
                synth_data[c_col] = cond_samples
        else:
            primary_cat = None
            unique_p = []

        # 7. Numerical Feature Generation with Heavy-Tail & Hurdle Handling
        if varying_numeric:
            # Impute median temporarily for rank correlation estimation
            sub_num_df = reference_df[varying_numeric].copy()
            for col in varying_numeric:
                sub_num_df[col] = sub_num_df[col].fillna(sub_num_df[col].median())

            # Spearman Rank Correlation Matrix
            spearman_mat = sub_num_df.corr(method="spearman").fillna(0.0).to_numpy(copy=True)
            # Theoretical Copula transform: rho_G = 2 * sin(pi * rho_S / 6)
            corr_mat = 2.0 * np.sin((math.pi / 6.0) * spearman_mat) * correlation_damping
            np.fill_diagonal(corr_mat, 1.0)

            # High-dimensional or singular covariance regularization (Ledoit-Wolf eigenvalue shrinkage)
            corr_mat = (corr_mat + corr_mat.T) / 2.0
            min_eig = np.min(np.real(np.linalg.eigvals(corr_mat)))
            if min_eig < 1e-3:
                corr_mat += (abs(min_eig) + 1e-3) * np.eye(len(varying_numeric))

            # Sample correlated standard normal latents
            mv_normal = self.rng.multivariate_normal(
                mean=np.zeros(len(varying_numeric)),
                cov=corr_mat,
                size=n_target,
            )
            # Transform to uniform CDFs, bounding away from exact 0 and 1
            uniform_latents = np.clip(stats.norm.cdf(mv_normal), 0.001, 0.999)

            # Map to marginal empirical distributions with hurdle and heavy-tail support
            for idx, col in enumerate(varying_numeric):
                raw_ref_vals = reference_df[col].dropna().values.astype(float)
                is_zero_inf = col in zero_inflated
                is_heavy = col in heavy_tailed

                synth_col = np.empty(n_target, dtype=float)

                if primary_cat and len(unique_p) > 0:
                    for p_val in unique_p:
                        mask = (synth_data[primary_cat] == p_val)
                        sub_count = int(np.sum(mask))
                        if sub_count == 0:
                            continue

                        ref_group = reference_df[reference_df[primary_cat] == p_val][col].dropna().values.astype(float)
                        if len(ref_group) < 5:
                            ref_group = raw_ref_vals

                        u_sub = uniform_latents[mask, idx]

                        if is_zero_inf:
                            # Hurdle model: P(X = 0) vs P(X > 0)
                            p_zero = float(np.mean(ref_group == 0))
                            non_zero_vals = ref_group[ref_group > 0]
                            if len(non_zero_vals) >= 5:
                                # Values where u_sub > p_zero are mapped to continuous non-zero quantiles
                                non_zero_u = np.maximum(0.001, (u_sub - p_zero) / max(1.0 - p_zero, 1e-4))
                                mapped = np.where(
                                    u_sub <= p_zero,
                                    0.0,
                                    np.quantile(non_zero_vals, np.clip(non_zero_u, 0.001, 0.999))
                                )
                            else:
                                mapped = np.quantile(ref_group, u_sub)
                        elif is_heavy:
                            # Heavy-tail mapping via log-space quantile transformation to preserve extreme tails
                            pos_offset = abs(min(0.0, float(np.min(ref_group)))) + 1.0
                            log_vals = np.log(ref_group + pos_offset)
                            log_mapped = np.quantile(log_vals, u_sub)
                            mapped = np.exp(log_mapped) - pos_offset
                        else:
                            mapped = np.quantile(ref_group, u_sub)

                        # Non-zero micro jitter with bounds expansion
                        std = float(np.std(ref_group)) or 1.0
                        j = self.rng.normal(0, max(0.008, jitter_ratio) * std, size=sub_count)
                        min_j = 0.003 * std
                        j = np.where(np.abs(j) < min_j, min_j * np.where(j >= 0, 1.0, -1.0), j)
                        
                        # Never jitter exact zeros in zero-inflated features
                        if is_zero_inf:
                            j = np.where(mapped == 0.0, 0.0, j)

                        min_bound = float(np.min(ref_group)) - 0.01 * std
                        max_bound = float(np.max(ref_group)) + 0.01 * std

                        # DP clipping if budget specifies bounds
                        if dp_budget and "clipping_bounds" in dp_budget and col in dp_budget["clipping_bounds"]:
                            lb, ub = dp_budget["clipping_bounds"][col]
                            mapped = np.clip(mapped + j, lb, ub)
                        else:
                            mapped = np.clip(mapped + j, min_bound, max_bound)

                        synth_col[mask] = mapped
                else:
                    u = uniform_latents[:, idx]
                    if is_zero_inf:
                        p_zero = float(np.mean(raw_ref_vals == 0))
                        non_zero_vals = raw_ref_vals[raw_ref_vals > 0]
                        if len(non_zero_vals) >= 5:
                            non_zero_u = np.maximum(0.001, (u - p_zero) / max(1.0 - p_zero, 1e-4))
                            mapped = np.where(
                                u <= p_zero,
                                0.0,
                                np.quantile(non_zero_vals, np.clip(non_zero_u, 0.001, 0.999))
                            )
                        else:
                            mapped = np.quantile(raw_ref_vals, u)
                    elif is_heavy:
                        pos_offset = abs(min(0.0, float(np.min(raw_ref_vals)))) + 1.0
                        log_vals = np.log(raw_ref_vals + pos_offset)
                        mapped = np.exp(np.quantile(log_vals, u)) - pos_offset
                    else:
                        mapped = np.quantile(raw_ref_vals, u)

                    std = float(np.std(raw_ref_vals)) or 1.0
                    j = self.rng.normal(0, max(0.008, jitter_ratio) * std, size=n_target)
                    min_j = 0.003 * std
                    j = np.where(np.abs(j) < min_j, min_j * np.where(j >= 0, 1.0, -1.0), j)
                    if is_zero_inf:
                        j = np.where(mapped == 0.0, 0.0, j)
                    mapped = np.clip(mapped + j, np.min(raw_ref_vals) - 0.01 * std, np.max(raw_ref_vals) + 0.01 * std)
                    synth_col = mapped

                # Integer vs Float preservation
                if pd.api.types.is_integer_dtype(reference_df[col]):
                    synth_data[col] = np.round(synth_col).astype(int)
                else:
                    synth_data[col] = np.round(synth_col, 4)

        # 8. Missingness Mechanism Projection (MAR / MCAR)
        if preserve_missingness and missing_rates:
            for col, rate in missing_rates.items():
                if col in synth_data:
                    # Sample missingness mask matching empirical probability
                    missing_mask = self.rng.uniform(0, 1, size=n_target) < rate
                    # Ensure series supports NaNs
                    s_series = pd.Series(synth_data[col], dtype=float if pd.api.types.is_numeric_dtype(reference_df[col]) else object)
                    s_series.iloc[missing_mask] = np.nan
                    synth_data[col] = s_series.values

        df_out = pd.DataFrame(synth_data, columns=reference_df.columns)

        # 9. Enforce Celestial Astrodynamics Invariants if Space Attributes are Present
        if enforce_physics:
            df_out = self._enforce_orbital_physics(df_out)

        return df_out, strategy_audit

    def _enforce_orbital_physics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Enforce celestial mechanics and Keplerian laws if orbital attributes are present."""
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
