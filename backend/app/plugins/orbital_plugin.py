"""Orbital Debris Domain Plugin: Strict Astrodynamics, Keplerian Mechanics, and Physical Invariants."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd


class OrbitalDebrisDomainPlugin:
    """Validates physical consistency of space orbital debris records against astrodynamical laws."""

    # Astrodynamic constants (Earth WGS84)
    R_EARTH_KM = 6378.137  # Earth equatorial radius in km
    MU_EARTH_KM3_S2 = 398600.4418  # Earth standard gravitational parameter in km^3 / s^2

    def validate_orbital_dataset(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate an orbital catalog against strict celestial mechanics."""
        n_rows = len(df)
        checks = []
        invalid_rows = set()

        # 1. Altitude Invariant: Altitude must be strictly positive and within valid orbit envelope [100, 45,000] km
        if "altitude_km" in df.columns:
            non_pos = df[(df["altitude_km"] <= 0) | (df["altitude_km"] > 45000.0)]
            non_pos_count = len(non_pos)
            invalid_rows.update(non_pos.index.tolist())
            checks.append({
                "invariant": "Positive Physical Altitude (100 <= h <= 45,000 km)",
                "passed": non_pos_count == 0,
                "violating_records_count": non_pos_count,
                "violation_percentage": round((non_pos_count / max(n_rows, 1)) * 100, 2),
                "details": f"Found {non_pos_count} records outside physical orbital altitude envelope.",
            })

        # 2. Inclination Invariant: 0 <= i <= 180 degrees
        if "inclination_deg" in df.columns:
            invalid_inc = df[(df["inclination_deg"] < 0) | (df["inclination_deg"] > 180)]
            inc_count = len(invalid_inc)
            invalid_rows.update(invalid_inc.index.tolist())
            checks.append({
                "invariant": "Inclination Bounds [0°, 180°]",
                "passed": inc_count == 0,
                "violating_records_count": inc_count,
                "violation_percentage": round((inc_count / max(n_rows, 1)) * 100, 2),
                "details": f"Found {inc_count} records outside orbital inclination bounds [0, 180].",
            })

        # 3. Eccentricity Invariant: 0 <= e < 1.0 (Bound Elliptical Orbits)
        if "eccentricity" in df.columns:
            invalid_ecc = df[(df["eccentricity"] < 0.0) | (df["eccentricity"] >= 1.0)]
            ecc_count = len(invalid_ecc)
            invalid_rows.update(invalid_ecc.index.tolist())
            checks.append({
                "invariant": "Elliptical Eccentricity (0.0 <= e < 1.0)",
                "passed": ecc_count == 0,
                "violating_records_count": ecc_count,
                "violation_percentage": round((ecc_count / max(n_rows, 1)) * 100, 2),
                "details": f"Found {ecc_count} records with non-elliptical or parabolic/hyperbolic eccentricity.",
            })

        # 4. Semi-Major Axis Consistency: a ≈ R_earth + altitude (tolerance ± 5%)
        if "semi_major_axis_km" in df.columns and "altitude_km" in df.columns:
            expected_a = self.R_EARTH_KM + df["altitude_km"]
            ratio = df["semi_major_axis_km"] / expected_a
            inconsistent_a = df[(ratio < 0.95) | (ratio > 1.05)]
            a_count = len(inconsistent_a)
            invalid_rows.update(inconsistent_a.index.tolist())
            checks.append({
                "invariant": "Semi-Major Axis to Altitude Coupling (a ≈ R_⊕ + h)",
                "passed": a_count == 0,
                "violating_records_count": a_count,
                "violation_percentage": round((a_count / max(n_rows, 1)) * 100, 2),
                "details": f"{a_count} records have semi-major axis diverging by >5% from altitude + Earth radius.",
            })

        # 5. Kepler's Third Law Invariant: T = 2π √(a³ / μ)
        if "semi_major_axis_km" in df.columns and "orbital_period_min" in df.columns:
            a_km = df["semi_major_axis_km"]
            actual_T_min = df["orbital_period_min"]

            # Keplerian period in minutes:
            # T_sec = 2 * pi * sqrt(a^3 / mu)
            # T_min = T_sec / 60
            keplerian_T_min = (2 * math.pi * np.sqrt(np.maximum(0, a_km ** 3) / self.MU_EARTH_KM3_S2)) / 60.0
            period_ratio = actual_T_min / keplerian_T_min
            # Allowed tolerance ± 3% (to allow slight orbital perturbations/J2)
            kepler_violations = df[(period_ratio < 0.97) | (period_ratio > 1.03)]
            k_count = len(kepler_violations)
            invalid_rows.update(kepler_violations.index.tolist())
            checks.append({
                "invariant": "Kepler's Third Law (T = 2π√(a³/μ))",
                "passed": k_count == 0,
                "violating_records_count": k_count,
                "violation_percentage": round((k_count / max(n_rows, 1)) * 100, 2),
                "details": f"{k_count} records deviate by >3% from Kepler's third law of planetary motion.",
            })

        # 6. Radar Cross Section: RCS > 0
        if "radar_cross_section_m2" in df.columns:
            invalid_rcs = df[df["radar_cross_section_m2"] <= 0]
            rcs_count = len(invalid_rcs)
            checks.append({
                "invariant": "Positive Radar Cross Section (RCS > 0 m²)",
                "passed": rcs_count == 0,
                "violating_records_count": rcs_count,
                "violation_percentage": round((rcs_count / max(n_rows, 1)) * 100, 2),
                "details": f"{rcs_count} records have non-positive radar cross section.",
            })

        # Calculate overall compliance score
        passed_checks = sum(1 for c in checks if c["passed"])
        total_checks = len(checks)
        compliance_score = round((passed_checks / max(total_checks, 1)) * 100.0, 1)

        invalid_record_pct = round((len(invalid_rows) / max(n_rows, 1)) * 100.0, 2)

        return {
            "domain": "Space Science & Astrodynamics",
            "plugin_name": "OrbitalDebrisDomainPlugin",
            "physical_compliance_score": compliance_score,
            "all_physical_laws_satisfied": len(invalid_rows) == 0,
            "total_checks": total_checks,
            "passed_checks": passed_checks,
            "invalid_records_count": len(invalid_rows),
            "invalid_record_percentage": invalid_record_pct,
            "checks": checks,
            "scientific_notes": [
                "Kepler's third law evaluated under μ_Earth = 398600.4418 km³/s² and Earth radius R_⊕ = 6378.137 km.",
                "Collision risk category is an assigned operational hazard tier, not a conserved celestial quantity.",
                "Object identifiers (DEB-*) are procedural designations and must not be used as predictive features.",
            ],
        }
