"""Comprehensive tests for Master Synthetic Data Platform features:
Multi-format Ingestion, Autonomous Profiler, Reference-based Generator,
Orbital Debris Astrodynamics Plugin, 6-Layer Independent Validator, Feedback Loop, and REST APIs.
"""
from __future__ import annotations

import io
import json
import pytest
import pandas as pd
import numpy as np
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.ingestion.file_ingestion import DataIngestionEngine
from backend.app.profiler.dataset_profiler import DatasetProfiler
from backend.app.generators.reference_generator import ReferenceBasedGenerator
from backend.app.plugins.orbital_plugin import OrbitalDebrisDomainPlugin
from backend.app.validators.independent_validator import IndependentValidator
from backend.app.feedback.improvement_loop import GenerationImprovementLoop


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sample_orbital_df():
    # Synthetic small orbital catalog
    data = {
        "object_id": [f"DEB-{i}" for i in range(100)],
        "altitude_km": np.linspace(400, 1200, 100),
        "semi_major_axis_km": 6378.137 + np.linspace(400, 1200, 100),
        "inclination_deg": np.linspace(20, 98, 100),
        "eccentricity": np.full(100, 0.02),
        "radar_cross_section_m2": np.full(100, 0.15),
        "collision_risk_category": ["Low (<10^-5)"] * 50 + ["Moderate (10^-5 to 10^-3)"] * 30 + ["Critical (>10^-3)"] * 20,
    }
    # Kepler's 3rd law: T = 2 * pi * sqrt(a^3 / mu) / 60
    mu = 398600.4418
    data["orbital_period_min"] = (2 * np.pi * np.sqrt(data["semi_major_axis_km"] ** 3 / mu)) / 60.0
    return pd.DataFrame(data)


# 1. Ingestion Engine Multi-Format Tests
def test_data_ingestion_csv(sample_orbital_df):
    csv_bytes = sample_orbital_df.to_csv(index=False).encode("utf-8")
    df, meta = DataIngestionEngine.ingest_bytes(csv_bytes, "test.csv")
    assert len(df) == 100
    assert meta["format"] == "csv"
    assert "altitude_km" in df.columns


def test_data_ingestion_json(sample_orbital_df):
    json_bytes = sample_orbital_df.to_json(orient="records").encode("utf-8")
    df, meta = DataIngestionEngine.ingest_bytes(json_bytes, "test.json")
    assert len(df) == 100
    assert meta["format"] == "json"


def test_data_ingestion_parquet(sample_orbital_df):
    buf = io.BytesIO()
    sample_orbital_df.to_parquet(buf, index=False)
    df, meta = DataIngestionEngine.ingest_bytes(buf.getvalue(), "test.parquet")
    assert len(df) == 100
    assert meta["format"] == "parquet"


def test_data_ingestion_excel(sample_orbital_df):
    buf = io.BytesIO()
    sample_orbital_df.to_excel(buf, index=False)
    df, meta = DataIngestionEngine.ingest_bytes(buf.getvalue(), "test.xlsx")
    assert len(df) == 100
    assert meta["format"] == "xlsx"


# 2. Autonomous Dataset Profiler Test
def test_dataset_profiler(sample_orbital_df):
    profile = DatasetProfiler.profile_dataset(sample_orbital_df, "Orbital Test")
    assert "numerical_profiles" in profile
    assert "categorical_profiles" in profile
    assert "altitude_km" in profile["numerical_profiles"]
    assert profile["numerical_profiles"]["altitude_km"]["mean"] > 0
    assert "correlation_matrix" in profile
    assert "markdown_summary" in profile


# 3. Reference-based Generator & Orbital Physics Plugin
def test_reference_generator_and_orbital_plugin(sample_orbital_df):
    gen = ReferenceBasedGenerator(seed=42)
    synth_df = gen.generate_from_reference(sample_orbital_df, target_rows=200, enforce_physics=True)
    assert len(synth_df) == 200
    assert "orbital_period_min" in synth_df.columns

    plugin = OrbitalDebrisDomainPlugin()
    val = plugin.validate_orbital_dataset(synth_df)
    assert val["all_physical_laws_satisfied"] is True
    assert val["invalid_records_count"] == 0
    assert val["physical_compliance_score"] == 100.0


# 4. Independent 6-Layer Validator
def test_independent_validator_6_layers(sample_orbital_df):
    gen = ReferenceBasedGenerator(seed=42)
    synth_df = gen.generate_from_reference(sample_orbital_df, target_rows=200, enforce_physics=True)

    validator = IndependentValidator(random_state=42)
    report = validator.validate(
        synthetic_df=synth_df,
        reference_df=sample_orbital_df,
        domain="orbital_debris",
        target_col="orbital_period_min",
    )

    assert report["overall_score"] >= 85.0
    assert report["grade"] in ("A", "A+", "B")
    assert report["status"] == "PASSED"
    assert bool(report["layer1_structural"]["passed"])
    assert bool(report["layer2_statistical"]["passed"])
    assert bool(report["layer3_relationships"]["passed"])
    assert bool(report["layer4_domain_physics"]["passed"])
    assert bool(report["layer5_privacy"]["passed"])
    assert bool(report["layer6_ml_utility"]["passed"])


# 5. Feedback Improvement Loop
def test_feedback_improvement_loop(sample_orbital_df):
    loop = GenerationImprovementLoop(random_state=42)
    res = loop.run_optimization_loop(
        reference_df=sample_orbital_df,
        target_rows=150,
        domain="orbital_debris",
        target_col="orbital_period_min",
        max_iterations=2,
    )
    assert res["convergence_status"] in ("CONVERGED", "MAX_ITERATIONS_REACHED")
    assert res["best_score"] >= 85.0
    assert len(res["iteration_history"]) >= 1


# 6. REST API Endpoints Flow
def test_api_upload_profile_and_reference_generate(client, sample_orbital_df):
    # Upload CSV file
    csv_bytes = sample_orbital_df.to_csv(index=False).encode("utf-8")
    upload_res = client.post(
        "/api/datasets/upload",
        files={"file": ("test_orbital.csv", csv_bytes, "text/csv")},
        data={"dataset_name": "API Test Orbital Reference", "domain": "Space"},
    )
    assert upload_res.status_code == 200
    upload_data = upload_res.json()
    ref_id = upload_data["dataset_id"]
    assert upload_data["record_count"] == 100

    # Profile endpoint
    profile_res = client.get(f"/api/datasets/{ref_id}/profile")
    assert profile_res.status_code == 200
    assert "profile" in profile_res.json()

    # Reference Generate endpoint
    gen_res = client.post(
        "/api/generation/reference-generate",
        json={
            "reference_dataset_id": ref_id,
            "target_rows": 250,
            "method": "gaussian_copula",
            "enforce_physics": True,
            "domain": "orbital_debris",
            "target_col": "orbital_period_min",
        },
    )
    assert gen_res.status_code == 200
    gen_data = gen_res.json()
    synth_id = gen_data["dataset_id"]
    assert gen_data["record_count"] == 250
    assert "validation_report" in gen_data
    assert gen_data["validation_report"]["overall_score"] >= 85.0

    # Independent Validate endpoint
    val_res = client.post(
        "/api/validation/independent-validate",
        json={
            "synthetic_dataset_id": synth_id,
            "reference_dataset_id": ref_id,
            "domain": "orbital_debris",
        },
    )
    assert val_res.status_code == 200
    assert "validation_report" in val_res.json()

    # Feedback Improve endpoint
    improve_res = client.post(
        "/api/feedback/improve",
        json={
            "reference_dataset_id": ref_id,
            "target_rows": 200,
            "domain": "orbital_debris",
            "max_iterations": 2,
        },
    )
    assert improve_res.status_code == 200
    imp_data = improve_res.json()
    assert "convergence_status" in imp_data
    assert imp_data["best_score"] >= 85.0
