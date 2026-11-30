"""Tests for natural language prompt parser."""
from app.parser import extract_row_count, parse_prompt_heuristic
from app.models import FieldType


def test_extract_row_count():
    assert extract_row_count("generate 100 rows of user data") == 100
    assert extract_row_count("make 25 orders") == 25
    assert extract_row_count("500 transactions please") == 500
    assert extract_row_count("create synthetic data") == 50  # default


def test_parse_prompt_preset_matching():
    schema_ecom = parse_prompt_heuristic("100 e-commerce orders with total and status")
    assert schema_ecom.target_row_count == 100
    assert schema_ecom.dataset_name == "ecommerce_orders"
    assert any(f.name == "order_id" for f in schema_ecom.fields)

    schema_patients = parse_prompt_heuristic("30 patient records for hospital visits")
    assert schema_patients.target_row_count == 30
    assert schema_patients.dataset_name == "healthcare_patients"
    assert any(f.name == "systolic_bp" for f in schema_patients.fields)

    schema_space = parse_prompt_heuristic("space")
    assert schema_space.target_row_count == 50
    assert schema_space.dataset_name == "space_missions"
    assert any(f.name == "mission_name" for f in schema_space.fields)
    assert any(f.name == "space_agency" for f in schema_space.fields)


def test_parse_prompt_custom_fields():
    prompt = "Create 20 users with full_name, email, age, and status (active, pending, banned)"
    schema = parse_prompt_heuristic(prompt)
    assert schema.target_row_count == 20
    field_names = [f.name for f in schema.fields]
    assert "email" in field_names
    assert "age" in field_names

    status_field = next(f for f in schema.fields if f.name == "status")
    assert status_field.type == FieldType.CHOICE
    assert "active" in status_field.constraints.choices
    assert "banned" in status_field.constraints.choices

