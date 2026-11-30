"""Automated API integration tests for SYNTHIQ backend."""
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_overview_metrics():
    res = client.get("/api/overview")
    assert res.status_code == 200
    data = res.json()
    assert data["total_datasets"] >= 2
    assert data["total_records"] >= 100
    assert "domain_distribution" in data


def test_domain_understanding_api():
    res = client.post("/api/understand", json={"prompt": "Space"})
    assert res.status_code == 200
    data = res.json()
    assert "Space" in data["domain"]
    assert len(data["suggested_categories"]) >= 3


def test_schema_planning_api():
    res = client.post("/api/schema/plan", json={"domain": "Space", "category_id": "orbital_debris", "target_rows": 20})
    assert res.status_code == 200
    schema = res.json()
    assert schema["dataset_name"] == "orbital_debris_catalog"
    col_names = [c["name"] for c in schema["columns"]]
    assert "altitude_km" in col_names


def test_dataset_generation_and_retrieval_flow():
    # 1. Plan schema
    plan_res = client.post("/api/schema/plan", json={"domain": "Healthcare", "target_rows": 15})
    assert plan_res.status_code == 200
    schema = plan_res.json()

    # 2. Generate and validate
    gen_res = client.post("/api/generate", json={"schema_spec": schema, "target_rows": 15, "seed": 42})
    assert gen_res.status_code == 200
    gen_data = gen_res.json()
    dataset_id = gen_data["dataset_id"]
    assert gen_data["record_count"] == 15

    # 3. Retrieve dataset
    get_res = client.get(f"/api/datasets/{dataset_id}")
    assert get_res.status_code == 200
    ds = get_res.json()
    assert len(ds["records"]) == 15

    # 4. Export CSV
    exp_res = client.get(f"/api/datasets/{dataset_id}/export?format=csv")
    assert exp_res.status_code == 200
    assert "text/csv" in exp_res.headers["content-type"]
    assert len(exp_res.text) > 0

    # 5. Export Parquet
    exp_p = client.get(f"/api/datasets/{dataset_id}/export?format=parquet")
    assert exp_p.status_code == 200
    assert exp_p.content[:4] == b"PAR1"


def test_assistant_api():
    res = client.post("/api/assistant", json={"message": "Add a timestamp column"})
    assert res.status_code == 200
    data = res.json()
    assert "event_timestamp" in data["reply"]
    assert data["suggested_action"] == "apply_schema_patch"
