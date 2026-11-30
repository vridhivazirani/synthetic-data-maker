"""Universal Schema Planner: Dynamically builds columns, physical units, distributions, and formulas."""
from __future__ import annotations

import math
import re
from typing import List, Optional

from app.core.types import (
    ColumnSpec,
    DataType,
    DatasetCategory,
    DistributionType,
    DomainConstraint,
    DomainIntelligence,
    GenerationMode,
    UniversalSchema,
)


class UniversalSchemaPlanner:
    """Plans research-grade universal schemas with exact units, distributions, and coupled formulas."""

    @classmethod
    def plan_schema(
        cls,
        intelligence: DomainIntelligence,
        category: Optional[DatasetCategory] = None,
        target_rows: int = 50,
        mode: GenerationMode = GenerationMode.AUTOMATIC,
        seed: Optional[int] = 42,
    ) -> UniversalSchema:
        cat = category or (intelligence.suggested_categories[0] if intelligence.suggested_categories else None)
        cat_id = cat.id if cat else "default"

        # Specialized high-fidelity physical & business models for primary categories
        if cat_id == "orbital_debris":
            return cls._plan_orbital_debris_schema(target_rows, mode, seed)
        elif cat_id == "satellite_telemetry":
            return cls._plan_satellite_telemetry_schema(target_rows, mode, seed)
        elif cat_id == "patient_encounters" or "health" in intelligence.domain.lower() or "patient" in intelligence.domain.lower():
            return cls._plan_clinical_encounters_schema(target_rows, mode, seed)
        elif cat_id == "crop_yield" or "agri" in intelligence.domain.lower():
            return cls._plan_crop_yield_schema(target_rows, mode, seed)
        elif cat_id == "qubit_calibration" or "quantum" in intelligence.domain.lower():
            return cls._plan_qubit_calibration_schema(target_rows, mode, seed)
        elif cat_id == "order_transactions" or "e-commerce" in intelligence.domain.lower() or "commerce" in intelligence.domain.lower():
            return cls._plan_ecommerce_schema(target_rows, mode, seed)
        elif cat_id == "fraud_detection" or "finance" in intelligence.domain.lower():
            return cls._plan_financial_fraud_schema(target_rows, mode, seed)
        elif "space" in intelligence.domain.lower():
            return cls._plan_space_missions_schema(target_rows, mode, seed)

        # Universal fallback schema builder for any open-ended domain
        return cls._plan_universal_custom_schema(intelligence, cat, target_rows, mode, seed)

    @classmethod
    def _plan_orbital_debris_schema(cls, rows: int, mode: GenerationMode, seed: Optional[int]) -> UniversalSchema:
        columns = [
            ColumnSpec(
                name="object_id",
                data_type=DataType.STRING,
                description="NORAD satellite catalog / debris tracking identifier",
                is_unique=True,
                regex_pattern=r"^DEB-[0-9]{5}$",
            ),
            ColumnSpec(
                name="object_type",
                data_type=DataType.CATEGORICAL,
                description="Debris classification",
                categories=["Rocket Body", "Defunct Payload", "Fragmentation Debris", "Mission-Related Debris"],
                category_weights=[0.15, 0.25, 0.50, 0.10],
                distribution=DistributionType.CATEGORICAL,
            ),
            ColumnSpec(
                name="altitude_km",
                data_type=DataType.FLOAT,
                description="Perigee orbital altitude above Earth surface",
                unit="km",
                min_value=200.0,
                max_value=35786.0,
                mean=850.0,
                std_dev=250.0,
                distribution=DistributionType.LOGNORMAL,
            ),
            ColumnSpec(
                name="inclination_deg",
                data_type=DataType.FLOAT,
                description="Orbital inclination relative to equatorial plane",
                unit="degrees",
                min_value=0.0,
                max_value=180.0,
                mean=65.0,
                std_dev=28.0,
                distribution=DistributionType.NORMAL,
            ),
            ColumnSpec(
                name="eccentricity",
                data_type=DataType.FLOAT,
                description="Orbital eccentricity (0 = circular, <1 = elliptical)",
                unit="ratio",
                min_value=0.0001,
                max_value=0.25,
                mean=0.015,
                std_dev=0.02,
                distribution=DistributionType.BETA,
            ),
            ColumnSpec(
                name="radar_cross_section_m2",
                data_type=DataType.FLOAT,
                description="Estimated physical radar cross-section",
                unit="m²",
                min_value=0.001,
                max_value=25.0,
                distribution=DistributionType.LOGNORMAL,
            ),
            ColumnSpec(
                name="semi_major_axis_km",
                data_type=DataType.FLOAT,
                description="Semi-major axis of orbit (Earth Radius R_earth ≈ 6378.14 km + altitude)",
                unit="km",
                min_value=6578.14,
                max_value=42164.14,
                distribution=DistributionType.DETERMINISTIC,
                formula="altitude_km + 6378.14",
            ),
            ColumnSpec(
                name="orbital_period_min",
                data_type=DataType.FLOAT,
                description="Keplerian orbital period T = 2*pi*sqrt(a^3 / mu) where mu = 398600.4418 km³/s²",
                unit="minutes",
                min_value=88.0,
                max_value=1440.0,
                distribution=DistributionType.DETERMINISTIC,
                formula="2 * 3.1415926535 * ((semi_major_axis_km ** 1.5) / 631.348) / 60.0",
            ),
            ColumnSpec(
                name="collision_risk_category",
                data_type=DataType.CATEGORICAL,
                description="10-year conjunction probability index",
                categories=["Low (<10^-5)", "Moderate (10^-5 to 10^-3)", "Critical (>10^-3)"],
                category_weights=[0.70, 0.25, 0.05],
                distribution=DistributionType.CATEGORICAL,
            ),
        ]

        constraints = [
            DomainConstraint(
                name="kepler_third_law",
                description="Orbital period must strictly correspond to semi-major axis by Kepler's Third Law (T ∝ a^(3/2))",
                formula="abs(orbital_period_min - (2 * 3.1415926535 * ((semi_major_axis_km ** 1.5) / 631.348) / 60.0)) <= 0.5",
                primary_column="orbital_period_min",
                dependent_columns=["semi_major_axis_km"],
                tolerance=0.05,
                physical_law="Kepler's 3rd Law of Planetary Motion",
            ),
            DomainConstraint(
                name="physical_altitude_positive",
                description="Altitude must be physically above the Karman line (100km)",
                formula="altitude_km >= 100.0",
                primary_column="altitude_km",
                tolerance=0.0,
                physical_law="Karman Line Boundary",
            ),
        ]

        return UniversalSchema(
            schema_id="space_debris_01",
            domain="Space Science & Aerospace",
            subdomain="Orbital Mechanics",
            dataset_name="orbital_debris_catalog",
            description="Orbital debris catalog with Keplerian orbital couplings and radar cross-sections",
            target_row_count=rows,
            columns=columns,
            constraints=constraints,
            generation_mode=mode,
            seed=seed,
        )

    @classmethod
    def _plan_satellite_telemetry_schema(cls, rows: int, mode: GenerationMode, seed: Optional[int]) -> UniversalSchema:
        columns = [
            ColumnSpec(name="satellite_id", data_type=DataType.STRING, regex_pattern=r"^SAT-[0-9]{4}$", is_unique=True),
            ColumnSpec(name="solar_flux_wm2", data_type=DataType.FLOAT, unit="W/m²", min_value=0.0, max_value=1420.0, mean=1361.0, std_dev=50.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="panel_temp_c", data_type=DataType.FLOAT, unit="°C", min_value=-150.0, max_value=125.0, mean=22.0, std_dev=35.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="battery_charge_pct", data_type=DataType.FLOAT, unit="%", min_value=15.0, max_value=100.0, mean=82.0, std_dev=12.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="bus_voltage_v", data_type=DataType.FLOAT, unit="V", min_value=26.0, max_value=34.0, mean=28.4, std_dev=0.8, distribution=DistributionType.NORMAL),
            ColumnSpec(name="downlink_rate_mbps", data_type=DataType.FLOAT, unit="Mbps", min_value=5.0, max_value=250.0, distribution=DistributionType.UNIFORM),
            ColumnSpec(name="subsystem_health", data_type=DataType.CATEGORICAL, categories=["Nominal", "Degraded", "Safe_Mode"], category_weights=[0.92, 0.06, 0.02]),
        ]
        return UniversalSchema(
            schema_id="sat_telemetry_01",
            domain="Space Science & Aerospace",
            subdomain="Satellite Operations",
            dataset_name="satellite_telemetry_stream",
            description="In-orbit satellite power, thermal, and RF telemetry readings",
            target_row_count=rows,
            columns=columns,
            constraints=[],
            generation_mode=mode,
            seed=seed,
        )

    @classmethod
    def _plan_clinical_encounters_schema(cls, rows: int, mode: GenerationMode, seed: Optional[int]) -> UniversalSchema:
        columns = [
            ColumnSpec(name="encounter_id", data_type=DataType.STRING, regex_pattern=r"^ENC-[0-9]{6}$", is_unique=True),
            ColumnSpec(name="patient_age", data_type=DataType.INTEGER, unit="years", min_value=18, max_value=95, mean=54.0, std_dev=18.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="systolic_bp", data_type=DataType.INTEGER, unit="mmHg", min_value=85, max_value=195, mean=124.0, std_dev=16.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="diastolic_bp", data_type=DataType.INTEGER, unit="mmHg", min_value=50, max_value=120, mean=78.0, std_dev=10.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="heart_rate_bpm", data_type=DataType.INTEGER, unit="bpm", min_value=45, max_value=140, mean=74.0, std_dev=12.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="spo2_pct", data_type=DataType.FLOAT, unit="%", min_value=88.0, max_value=100.0, mean=97.5, std_dev=1.8, distribution=DistributionType.NORMAL),
            ColumnSpec(name="diagnosis_category", data_type=DataType.CATEGORICAL, categories=["Cardiovascular", "Respiratory", "Orthopedic", "Endocrine", "General"]),
            ColumnSpec(name="length_of_stay_days", data_type=DataType.INTEGER, unit="days", min_value=1, max_value=30, mean=4.2, std_dev=3.5, distribution=DistributionType.EXPONENTIAL),
        ]
        constraints = [
            DomainConstraint(
                name="systolic_gt_diastolic",
                description="Systolic blood pressure must exceed diastolic blood pressure by physiological law",
                formula="systolic_bp > diastolic_bp",
                primary_column="systolic_bp",
                dependent_columns=["diastolic_bp"],
                physical_law="Cardiovascular Hemodynamics",
            )
        ]
        return UniversalSchema(
            schema_id="clinical_01",
            domain="Healthcare & Clinical Medicine",
            subdomain="Inpatient Care",
            dataset_name="inpatient_clinical_encounters",
            description="Hospital patient encounters with hemodynamic vital signs",
            target_row_count=rows,
            columns=columns,
            constraints=constraints,
            generation_mode=mode,
            seed=seed,
        )

    @classmethod
    def _plan_crop_yield_schema(cls, rows: int, mode: GenerationMode, seed: Optional[int]) -> UniversalSchema:
        columns = [
            ColumnSpec(name="plot_id", data_type=DataType.STRING, regex_pattern=r"^PARCEL-[0-9]{4}$", is_unique=True),
            ColumnSpec(name="crop_type", data_type=DataType.CATEGORICAL, categories=["Wheat", "Corn", "Soybean", "Barley", "Canola"]),
            ColumnSpec(name="soil_ph", data_type=DataType.FLOAT, unit="pH", min_value=5.0, max_value=8.5, mean=6.6, std_dev=0.6, distribution=DistributionType.NORMAL),
            ColumnSpec(name="moisture_pct", data_type=DataType.FLOAT, unit="%", min_value=10.0, max_value=45.0, mean=26.0, std_dev=6.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="nitrogen_ppm", data_type=DataType.FLOAT, unit="ppm", min_value=15.0, max_value=120.0, mean=55.0, std_dev=18.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="rainfall_mm", data_type=DataType.FLOAT, unit="mm", min_value=150.0, max_value=950.0, distribution=DistributionType.UNIFORM),
            ColumnSpec(name="yield_tonnes_per_ha", data_type=DataType.FLOAT, unit="t/ha", min_value=1.5, max_value=12.0, mean=5.8, std_dev=1.8, distribution=DistributionType.NORMAL),
        ]
        return UniversalSchema(
            schema_id="agri_01",
            domain="Agriculture & Agronomy",
            subdomain="Crop Yield Modeling",
            dataset_name="crop_yield_sensor_dataset",
            description="Soil moisture, chemistry, and crop yield parameters across farm parcels",
            target_row_count=rows,
            columns=columns,
            constraints=[],
            generation_mode=mode,
            seed=seed,
        )

    @classmethod
    def _plan_qubit_calibration_schema(cls, rows: int, mode: GenerationMode, seed: Optional[int]) -> UniversalSchema:
        columns = [
            ColumnSpec(name="qubit_id", data_type=DataType.STRING, regex_pattern=r"^Q-[0-9]{3}$", is_unique=True),
            ColumnSpec(name="frequency_ghz", data_type=DataType.FLOAT, unit="GHz", min_value=4.5, max_value=5.8, mean=5.12, std_dev=0.25, distribution=DistributionType.NORMAL),
            ColumnSpec(name="t1_relaxation_us", data_type=DataType.FLOAT, unit="μs", min_value=35.0, max_value=220.0, mean=110.0, std_dev=30.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="t2_dephasing_us", data_type=DataType.FLOAT, unit="μs", min_value=20.0, max_value=180.0, mean=95.0, std_dev=28.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="readout_fidelity_pct", data_type=DataType.FLOAT, unit="%", min_value=94.0, max_value=99.9, mean=98.6, std_dev=0.8, distribution=DistributionType.NORMAL),
            ColumnSpec(name="single_qubit_gate_error", data_type=DataType.FLOAT, unit="error rate", min_value=0.0001, max_value=0.005, distribution=DistributionType.LOGNORMAL),
        ]
        constraints = [
            DomainConstraint(
                name="t2_le_2t1",
                description="Dephasing time T2 cannot exceed 2 * T1 by fundamental quantum mechanics",
                formula="t2_dephasing_us <= 2.0 * t1_relaxation_us",
                primary_column="t2_dephasing_us",
                dependent_columns=["t1_relaxation_us"],
                physical_law="Quantum Coherence Limit T2 <= 2*T1",
            )
        ]
        return UniversalSchema(
            schema_id="quantum_01",
            domain="Quantum Computing & Physics",
            subdomain="Qubit Coherence",
            dataset_name="superconducting_qubit_calibration",
            description="Quantum hardware calibration data testing T1/T2 coherence limits",
            target_row_count=rows,
            columns=columns,
            constraints=constraints,
            generation_mode=mode,
            seed=seed,
        )

    @classmethod
    def _plan_ecommerce_schema(cls, rows: int, mode: GenerationMode, seed: Optional[int]) -> UniversalSchema:
        columns = [
            ColumnSpec(name="order_id", data_type=DataType.STRING, regex_pattern=r"^ORD-[0-9]{6}$", is_unique=True),
            ColumnSpec(name="customer_name", data_type=DataType.STRING, faker_provider="name"),
            ColumnSpec(name="customer_email", data_type=DataType.STRING, faker_provider="email"),
            ColumnSpec(name="items_count", data_type=DataType.INTEGER, unit="items", min_value=1, max_value=15, distribution=DistributionType.UNIFORM),
            ColumnSpec(name="subtotal_usd", data_type=DataType.FLOAT, unit="USD", min_value=10.0, max_value=1500.0, distribution=DistributionType.LOGNORMAL),
            ColumnSpec(name="tax_usd", data_type=DataType.FLOAT, unit="USD", min_value=0.0, max_value=150.0, distribution=DistributionType.DETERMINISTIC, formula="round(subtotal_usd * 0.08, 2)"),
            ColumnSpec(name="total_amount_usd", data_type=DataType.FLOAT, unit="USD", min_value=10.0, max_value=1650.0, distribution=DistributionType.DETERMINISTIC, formula="round(subtotal_usd + tax_usd, 2)"),
            ColumnSpec(name="payment_status", data_type=DataType.CATEGORICAL, categories=["Paid", "Pending", "Refunded", "Failed"], category_weights=[0.85, 0.08, 0.04, 0.03]),
            ColumnSpec(name="order_date", data_type=DataType.DATE, faker_provider="date"),
        ]
        constraints = [
            DomainConstraint(
                name="total_eq_subtotal_plus_tax",
                description="Total amount must equal subtotal + tax",
                formula="abs(total_amount_usd - (subtotal_usd + tax_usd)) <= 0.05",
                primary_column="total_amount_usd",
                dependent_columns=["subtotal_usd", "tax_usd"],
                physical_law="Financial Transaction Consistency",
            )
        ]
        return UniversalSchema(
            schema_id="ecom_01",
            domain="E-Commerce & Digital Retail",
            subdomain="Order Fulfillment",
            dataset_name="ecommerce_orders",
            description="E-commerce transactions with mathematical accounting integrity",
            target_row_count=rows,
            columns=columns,
            constraints=constraints,
            generation_mode=mode,
            seed=seed,
        )

    @classmethod
    def _plan_financial_fraud_schema(cls, rows: int, mode: GenerationMode, seed: Optional[int]) -> UniversalSchema:
        columns = [
            ColumnSpec(name="tx_id", data_type=DataType.STRING, regex_pattern=r"^TX-[0-9]{8}$", is_unique=True),
            ColumnSpec(name="account_id", data_type=DataType.STRING, regex_pattern=r"^ACC-[0-9]{6}$"),
            ColumnSpec(name="amount_usd", data_type=DataType.FLOAT, unit="USD", min_value=1.0, max_value=15000.0, distribution=DistributionType.LOGNORMAL),
            ColumnSpec(name="merchant_category", data_type=DataType.CATEGORICAL, categories=["Retail", "Travel", "Grocery", "Electronics", "Entertainment"]),
            ColumnSpec(name="is_international", data_type=DataType.BOOLEAN),
            ColumnSpec(name="risk_score", data_type=DataType.FLOAT, unit="score 0-1", min_value=0.0, max_value=1.0, mean=0.18, std_dev=0.22, distribution=DistributionType.BETA),
            ColumnSpec(name="is_fraud", data_type=DataType.BOOLEAN),
        ]
        return UniversalSchema(
            schema_id="fraud_01",
            domain="Financial Systems & Banking",
            subdomain="Fraud Detection",
            dataset_name="financial_transactions",
            description="Card transactions and anomaly risk metrics",
            target_row_count=rows,
            columns=columns,
            constraints=[],
            generation_mode=mode,
            seed=seed,
        )

    @classmethod
    def _plan_space_missions_schema(cls, rows: int, mode: GenerationMode, seed: Optional[int]) -> UniversalSchema:
        columns = [
            ColumnSpec(name="mission_id", data_type=DataType.STRING, regex_pattern=r"^MSN-[0-9]{5}$", is_unique=True),
            ColumnSpec(name="mission_name", data_type=DataType.STRING, description="Spacecraft or mission moniker"),
            ColumnSpec(name="agency", data_type=DataType.CATEGORICAL, categories=["NASA", "ESA", "ISRO", "JAXA", "SpaceX", "Rocket Lab", "Blue Origin"]),
            ColumnSpec(name="destination", data_type=DataType.CATEGORICAL, categories=["Low Earth Orbit", "Moon", "Mars", "Europa", "Titan", "Lagrange L2", "Asteroid Belt"]),
            ColumnSpec(name="payload_mass_kg", data_type=DataType.FLOAT, unit="kg", min_value=50.0, max_value=55000.0, distribution=DistributionType.LOGNORMAL),
            ColumnSpec(name="launch_date", data_type=DataType.DATE),
            ColumnSpec(name="budget_million_usd", data_type=DataType.FLOAT, unit="million USD", min_value=15.0, max_value=4500.0, distribution=DistributionType.LOGNORMAL),
            ColumnSpec(name="is_crewed", data_type=DataType.BOOLEAN),
            ColumnSpec(name="mission_status", data_type=DataType.CATEGORICAL, categories=["Active", "Completed", "Scheduled", "En Route", "Retired"]),
        ]
        return UniversalSchema(
            schema_id="space_missions_01",
            domain="Space Science & Aerospace",
            subdomain="Planetary Science",
            dataset_name="space_exploration_missions",
            description="Deep space exploration missions and launch manifests",
            target_row_count=rows,
            columns=columns,
            constraints=[],
            generation_mode=mode,
            seed=seed,
        )

    @classmethod
    def _plan_universal_custom_schema(
        cls,
        intelligence: DomainIntelligence,
        category: Optional[DatasetCategory],
        rows: int,
        mode: GenerationMode,
        seed: Optional[int],
    ) -> UniversalSchema:
        clean_name = re.sub(r"[^\w]", "_", intelligence.domain.lower())
        cat_name = category.name if category else f"{intelligence.domain} Dataset"

        columns = [
            ColumnSpec(name="record_id", data_type=DataType.STRING, regex_pattern=r"^REC-[0-9]{6}$", is_unique=True),
            ColumnSpec(name="entity_name", data_type=DataType.STRING, description="Domain entity designation", faker_provider="company"),
            ColumnSpec(name="category", data_type=DataType.CATEGORICAL, categories=["Tier_1", "Tier_2", "Tier_3", "Specialized"]),
            ColumnSpec(name="metric_a", data_type=DataType.FLOAT, unit="units", min_value=1.0, max_value=100.0, mean=50.0, std_dev=15.0, distribution=DistributionType.NORMAL),
            ColumnSpec(name="metric_b", data_type=DataType.FLOAT, unit="units", min_value=10.0, max_value=500.0, distribution=DistributionType.LOGNORMAL),
            ColumnSpec(name="efficiency_ratio", data_type=DataType.FLOAT, unit="ratio", min_value=0.0, max_value=1.0, mean=0.75, std_dev=0.12, distribution=DistributionType.BETA),
            ColumnSpec(name="recorded_date", data_type=DataType.DATE),
            ColumnSpec(name="is_active", data_type=DataType.BOOLEAN),
        ]

        return UniversalSchema(
            schema_id=f"custom_{clean_name}",
            domain=intelligence.domain,
            subdomain=intelligence.subdomains[0] if intelligence.subdomains else "General",
            dataset_name=f"{clean_name}_data",
            description=f"Synthesized research schema for {cat_name}",
            target_row_count=rows,
            columns=columns,
            constraints=[],
            generation_mode=mode,
            seed=seed,
        )

