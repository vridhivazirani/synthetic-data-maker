"""Tests for synthetic data generation and validation retry pipeline."""
from app.generator import SyntheticDataGenerator
from app.parser import parse_prompt_heuristic
from app.presets import PRESETS
from app.validator import DataValidator
from app.exporter import DataExporter


def test_generator_and_validator_e2e():
    schema = PRESETS["E-Commerce Orders"]
    schema.target_row_count = 25

    gen = SyntheticDataGenerator(seed=123)
    raw_rows = gen.generate_dataset(schema, row_count=25)

    assert len(raw_rows) == 25
    for row in raw_rows:
        assert "order_id" in row
        assert "customer_email" in row
        assert row["total_amount"] >= row["subtotal"]

    # Validate
    validator = DataValidator(schema)
    validated_rows, results, summary = validator.validate_and_repair(raw_rows)

    assert len(validated_rows) == 25
    assert summary.valid_rows == 25
    assert summary.pass_rate == 100.0


def test_healthcare_dates_rule():
    schema = PRESETS["Healthcare Patient Records"]
    schema.target_row_count = 20

    gen = SyntheticDataGenerator(seed=456)
    raw_rows = gen.generate_dataset(schema, row_count=20)

    validator = DataValidator(schema)
    validated_rows, results, summary = validator.validate_and_repair(raw_rows)

    assert summary.valid_rows == 20
    for row in validated_rows:
        assert row["systolic_bp"] > row["diastolic_bp"]
        assert row["discharge_date"] >= row["admission_date"]


def test_exporter_formats():
    records = [
        {"id": 1, "name": "Alice", "active": True, "score": 95.5},
        {"id": 2, "name": "Bob", "active": False, "score": 88.0},
    ]

    csv_out = DataExporter.to_csv(records)
    assert "Alice" in csv_out
    assert "Bob" in csv_out

    json_out = DataExporter.to_json(records)
    assert '"score": 95.5' in json_out

    excel_bytes = DataExporter.to_excel_bytes(records)
    assert len(excel_bytes) > 0

    sql_out = DataExporter.to_sql("users", records)
    assert "CREATE TABLE IF NOT EXISTS users" in sql_out
    assert "INSERT INTO users" in sql_out

