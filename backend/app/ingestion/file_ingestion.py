"""Multi-Format Data Ingestion Engine for CSV, Excel, JSON, and Parquet datasets."""
from __future__ import annotations

import io
import json
from typing import Any, Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd
from charset_normalizer import from_bytes


class DataIngestionEngine:
    """Safely ingests, inspects, and normalizes tabular datasets without mutating raw inputs."""

    MAX_FILE_SIZE_BYTES = 100 * 1024 * 1024  # 100 MB limit

    @classmethod
    def ingest_bytes(
        cls,
        content: bytes,
        filename: str,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Parse raw file bytes into internal DataFrame and ingestion audit summary."""
        if len(content) > cls.MAX_FILE_SIZE_BYTES:
            raise ValueError(f"File size exceeds maximum permitted limit ({cls.MAX_FILE_SIZE_BYTES / (1024*1024)} MB)")

        filename_lower = filename.lower()
        encoding_detected = "utf-8"

        # 1. Parse File Format
        if filename_lower.endswith(".csv") or filename_lower.endswith(".txt"):
            # Detect encoding
            detection = from_bytes(content[:100000]).best()
            if detection and detection.encoding:
                encoding_detected = detection.encoding
            try:
                df = pd.read_csv(io.BytesIO(content), encoding=encoding_detected)
            except Exception:
                df = pd.read_csv(io.BytesIO(content), encoding="utf-8", errors="replace")

        elif filename_lower.endswith(".xlsx") or filename_lower.endswith(".xls"):
            encoding_detected = "binary-excel"
            df = pd.read_excel(io.BytesIO(content))

        elif filename_lower.endswith(".parquet") or filename_lower.endswith(".pq"):
            encoding_detected = "binary-parquet"
            df = pd.read_parquet(io.BytesIO(content))

        elif filename_lower.endswith(".json"):
            # Detect encoding
            detection = from_bytes(content[:100000]).best()
            if detection and detection.encoding:
                encoding_detected = detection.encoding
            try:
                data = json.loads(content.decode(encoding_detected))
            except Exception:
                data = json.loads(content.decode("utf-8", errors="replace"))

            if isinstance(data, list):
                df = pd.DataFrame(data)
            elif isinstance(data, dict):
                # Try records or orient
                if "records" in data and isinstance(data["records"], list):
                    df = pd.DataFrame(data["records"])
                else:
                    df = pd.DataFrame([data])
            else:
                raise ValueError("JSON content must be a list of records or dictionary")
        else:
            # Fallback attempt as CSV
            try:
                df = pd.read_csv(io.BytesIO(content))
            except Exception as e:
                raise ValueError(f"Unsupported or unrecognizable file format for '{filename}': {str(e)}")

        if df.empty:
            raise ValueError(f"Ingested dataset '{filename}' is empty.")

        # 2. Non-Destructive Inspection Metadata
        n_rows, n_cols = df.shape
        columns_meta = cls._inspect_columns(df)
        missing_summary = cls._inspect_missing(df)
        duplicate_summary = cls._inspect_duplicates(df)
        outlier_summary = cls._inspect_outliers(df)

        metadata = {
            "filename": filename,
            "format": filename_lower.split(".")[-1],
            "encoding": encoding_detected,
            "file_size_bytes": len(content),
            "record_count": n_rows,
            "column_count": n_cols,
            "columns": columns_meta,
            "missing_values": missing_summary,
            "duplicates": duplicate_summary,
            "outliers": outlier_summary,
        }

        return df, metadata

    @classmethod
    def ingest_file(cls, filepath: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Ingest directly from local filesystem path."""
        with open(filepath, "rb") as f:
            content = f.read()
        return cls.ingest_bytes(content, filename=filepath.split("/")[-1])

    @staticmethod
    def _inspect_columns(df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Infer accurate data types, uniqueness, and nullability."""
        cols = []
        n_rows = len(df)

        for col in df.columns:
            s = df[col]
            n_unique = s.nunique(dropna=True)
            null_count = int(s.isnull().sum())
            null_ratio = round(null_count / n_rows, 4) if n_rows > 0 else 0.0

            # Determine semantic type
            inferred_type = "string"
            if pd.api.types.is_bool_dtype(s):
                inferred_type = "boolean"
            elif pd.api.types.is_integer_dtype(s):
                inferred_type = "integer"
            elif pd.api.types.is_float_dtype(s):
                inferred_type = "float"
            elif pd.api.types.is_datetime64_any_dtype(s):
                inferred_type = "datetime"
            else:
                # Try date parse on sample only if string contains date indicators
                sample = s.dropna().astype(str).head(20)
                is_date = False
                if len(sample) > 0 and any("-" in str(v) or "/" in str(v) or ":" in str(v) for v in sample):
                    try:
                        pd.to_datetime(sample, errors="raise", format="mixed")
                        is_date = True
                    except Exception:
                        is_date = False

                if is_date:
                    inferred_type = "datetime"
                elif n_unique <= 20 and n_rows > 30:
                    inferred_type = "categorical"
                else:
                    inferred_type = "string"

            # Check if identifier
            is_id = False
            col_lower = str(col).lower()
            if (n_unique == n_rows and n_rows > 5) or ("id" in col_lower and n_unique / max(n_rows, 1) > 0.9):
                is_id = True

            cols.append({
                "name": str(col),
                "inferred_type": inferred_type,
                "null_count": null_count,
                "null_ratio": null_ratio,
                "unique_values_count": n_unique,
                "is_unique": n_unique == n_rows,
                "is_identifier": is_id,
                "sample_values": [None if pd.isna(v) else v for v in s.dropna().head(3).tolist()],
            })
        return cols

    @staticmethod
    def _inspect_missing(df: pd.DataFrame) -> Dict[str, Any]:
        """Detailed missing value overview."""
        n_rows = len(df)
        total_cells = df.size
        null_cells = int(df.isnull().sum().sum())
        cols_with_nulls = {
            col: int(df[col].isnull().sum())
            for col in df.columns
            if df[col].isnull().sum() > 0
        }

        return {
            "total_missing_cells": null_cells,
            "overall_missing_ratio": round(null_cells / max(total_cells, 1), 4),
            "columns_with_missing_count": len(cols_with_nulls),
            "breakdown_by_column": cols_with_nulls,
        }

    @staticmethod
    def _inspect_duplicates(df: pd.DataFrame) -> Dict[str, Any]:
        """Detect duplicate rows."""
        n_rows = len(df)
        duplicate_count = int(df.duplicated().sum())
        return {
            "duplicate_records_count": duplicate_count,
            "duplicate_ratio": round(duplicate_count / max(n_rows, 1), 4),
            "is_duplicate_free": duplicate_count == 0,
        }

    @staticmethod
    def _inspect_outliers(df: pd.DataFrame) -> Dict[str, Any]:
        """Detect IQR-based extreme outliers on numerical columns."""
        outliers_by_col = {}
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                vals = df[col].dropna()
                if len(vals) >= 8:
                    q25, q75 = np.percentile(vals, [25, 75])
                    iqr = q75 - q25
                    lower_bound = q25 - 2.5 * iqr
                    upper_bound = q75 + 2.5 * iqr
                    outliers = vals[(vals < lower_bound) | (vals > upper_bound)]
                    if len(outliers) > 0:
                        outliers_by_col[str(col)] = {
                            "count": len(outliers),
                            "ratio": round(len(outliers) / len(vals), 4),
                            "lower_bound": round(float(lower_bound), 3),
                            "upper_bound": round(float(upper_bound), 3),
                        }
        return outliers_by_col
