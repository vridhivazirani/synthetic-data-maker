"""Comprehensive Test Suite for Master Platform Modules: Relational, Scenarios, Doctor, ML Lab, and Docs."""
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.generators.relational_generator import MultiTableRelationalGenerator
from backend.app.scenarios.simulator import ScenarioSimulator
from backend.app.validators.doctor import DataQualityDoctor
from backend.app.ml_lab.evaluation_lab import FidelityEvaluationLab
from backend.app.ml_lab.ml_readiness import MLReadinessLab
from backend.app.services.docs_generator import DataDocumentationGenerator

client = TestClient(app)


def test_relational_generator_ecommerce():
    gen = MultiTableRelationalGenerator(seed=42)
    res = gen.generate_relational_dataset("ecommerce", base_size=20)
    assert "tables" in res
    assert "customers" in res["tables"]
    assert "orders" in res["tables"]
    assert "order_items" in res["tables"]
    assert len(res["tables"]["customers"]) >= 20
    assert len(res["tables"]["orders"]) >= 20
    assert res["referential_integrity"]["orphan_orders"] == 0
    assert len(res["erd"]["nodes"]) >= 5


def test_relational_api():
    resp = client.get("/api/v1/relational/domains")
    assert resp.status_code == 200
    assert len(resp.json()["domains"]) >= 3

    post_resp = client.post("/api/v1/relational/generate", json={"domain": "healthcare", "base_size": 15})
    assert post_resp.status_code == 200
    data = post_resp.json()
    assert data["status"] == "success"
    assert "patients" in data["tables"]
    assert data["referential_integrity"]["orphan_encounters"] == 0


def test_scenario_simulator():
    sim = ScenarioSimulator()
    records = [
        {"satellite_id": "SAT-1", "atmospheric_drag": 1.2, "collision_risk_prob": 0.05},
        {"satellite_id": "SAT-2", "atmospheric_drag": 1.8, "collision_risk_prob": 0.08},
    ]
    rules = [
        {"column": "atmospheric_drag", "operation": "multiply", "value": 2.0},
        {"column": "collision_risk_prob", "operation": "multiply", "value": 1.5, "max_val": 1.0},
    ]
    res = sim.simulate(records, rules, "Solar Flare", "Test")
    assert res["records_perturbed_count"] == 2
    assert res["delta_analysis"]["atmospheric_drag"]["percentage_change"] == 100.0
    assert res["perturbed_records"][0]["atmospheric_drag"] == 2.4


def test_scenario_api():
    records = [{"price": 100.0, "quantity": 2}, {"price": 200.0, "quantity": 4}]
    resp = client.post("/api/v1/scenarios/simulate", json={
        "records": records,
        "scenario_name": "Inflation Spike",
        "rules": [{"column": "price", "operation": "multiply", "value": 1.2}],
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["delta_analysis"]["price"]["scenario_mean"] == 180.0


def test_quality_doctor_diagnose_and_repair():
    doctor = DataQualityDoctor()
    dirty_records = [
        {"id": 1, "age": 25, "income": -500.0, "probability": 1.4, "notes": None},
        {"id": 2, "age": 30, "income": 4000.0, "probability": 0.8, "notes": "ok"},
        {"id": 3, "age": 35, "income": 5000.0, "probability": -0.1, "notes": ""},
    ]
    diag = doctor.diagnose(dirty_records)
    assert diag["issues_count"] >= 3
    assert diag["critical_issues"] >= 1

    repair = doctor.repair_dataset(dirty_records)
    assert repair["health_gain"] > 0
    assert repair["repaired_records"][0]["income"] == 500.0
    assert 0.0 <= repair["repaired_records"][0]["probability"] <= 1.0
    assert repair["repaired_records"][0]["notes"] == "ok"


def test_doctor_api():
    dirty_records = [
        {"id": 1, "value": -10.0, "prob": 1.5, "price": -50.0},
        {"id": 2, "value": 20.0, "prob": 0.5, "price": 100.0},
    ]
    resp = client.post("/api/v1/doctor/diagnose", json={"records": dirty_records})
    assert resp.status_code == 200
    assert resp.json()["critical_issues"] > 0

    repair_resp = client.post("/api/v1/doctor/repair", json={"records": dirty_records})
    assert repair_resp.status_code == 200
    assert repair_resp.json()["health_gain"] > 0


def test_ml_readiness_classification():
    lab = MLReadinessLab()
    records = []
    for i in range(50):
        records.append({
            "id": f"rec_{i}",
            "feature1": float(i),
            "feature2": float(i * 2 + 1),
            "target": "high" if i > 25 else "low",
        })
    result = lab.train_and_evaluate(records, target_column="target", model_name="random_forest")
    assert result["task_type"] == "classification"
    assert "accuracy" in result["metrics"]
    assert result["metrics"]["accuracy"] >= 0.8
    assert len(result["feature_importances"]) >= 1


def test_evaluation_lab_fidelity():
    lab = FidelityEvaluationLab()
    real = [{"x": float(i), "cat": "A" if i % 2 == 0 else "B"} for i in range(40)]
    synth = [{"x": float(i + 0.1), "cat": "A" if i % 2 == 0 else "B"} for i in range(40)]

    res = lab.evaluate(real, synth)
    assert res["overall_fidelity_score"] >= 80.0
    assert res["fidelity_rating"] in ["Excellent Fidelity", "High Fidelity"]


def test_docs_generator():
    meta = {"name": "Orbital Telemetry", "domain": "Space", "subdomain": "Debris"}
    schema = [
        {"name": "altitude_km", "type": "float", "unit": "km", "description": "Orbital height"},
        {"name": "debris_name", "type": "string", "unit": None, "description": "Catalog moniker"},
    ]
    records = [{"altitude_km": 550.2, "debris_name": "COSMOS-2251"}]

    doc = DataDocumentationGenerator.generate_documentation(meta, records, schema)
    assert "Markdown" in doc["markdown_documentation"] or "Data Sheet" in doc["markdown_documentation"]
    assert len(doc["data_dictionary"]) == 2
