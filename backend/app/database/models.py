"""SQLAlchemy database models for SYNTHIQ datasets, validation runs, and audit logs."""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from backend.app.database.session import Base


class DatasetModel(Base):
    """Stores generated datasets, schemas, and records."""
    __tablename__ = "datasets"

    id = Column(String(36), primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    domain = Column(String(128), nullable=False, index=True)
    subdomain = Column(String(128), nullable=True)
    description = Column(Text, nullable=True)
    record_count = Column(Integer, default=0)
    column_count = Column(Integer, default=0)
    format = Column(String(32), default="json")
    generation_mode = Column(String(32), default="automatic")
    seed = Column(Integer, nullable=True)
    schema_json = Column(Text, nullable=False)   # UniversalSchema JSON
    records_json = Column(Text, nullable=False)  # Raw records JSON
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    validation_runs = relationship("ValidationRunModel", back_populates="dataset", cascade="all, delete-orphan")

    @property
    def records(self) -> List[Dict[str, Any]]:
        if not self.records_json:
            return []
        try:
            return json.loads(self.records_json)
        except Exception:
            return []

    @property
    def schema_def(self) -> Any:
        if not self.schema_json:
            return None
        try:
            return json.loads(self.schema_json)
        except Exception:
            return None


class ValidationRunModel(Base):
    """Stores 6-layer research validation execution results."""
    __tablename__ = "validation_runs"

    id = Column(String(36), primary_key=True, index=True)
    dataset_id = Column(String(36), ForeignKey("datasets.id"), nullable=False, index=True)
    run_timestamp = Column(DateTime, default=datetime.utcnow)
    overall_health = Column(Float, default=100.0)
    structural_score = Column(Float, default=100.0)
    statistical_score = Column(Float, default=100.0)
    relational_score = Column(Float, default=100.0)
    domain_score = Column(Float, default=100.0)
    privacy_score = Column(Float, default=100.0)
    utility_score = Column(Float, default=100.0)
    passed = Column(Boolean, default=True)
    report_markdown = Column(Text, nullable=True)
    report_json = Column(Text, nullable=True)
    audit_summary_json = Column(Text, nullable=True)

    # Relationships
    dataset = relationship("DatasetModel", back_populates="validation_runs")


class AuditLogModel(Base):
    """Stores immutable audit logs for compliance, generation, and self-healing operations."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    action = Column(String(128), nullable=False)
    domain = Column(String(128), nullable=True)
    dataset_id = Column(String(36), nullable=True)
    details = Column(Text, nullable=True)
    status = Column(String(32), default="success")


class ProjectSettingModel(Base):
    """Stores global platform configurations and credentials."""
    __tablename__ = "project_settings"

    key = Column(String(64), primary_key=True)
    value = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
