"""Multi-format data exporters: CSV, JSON, Excel, and SQL."""
from __future__ import annotations

import io
import json
from typing import Any, Dict, List

import pandas as pd


class DataExporter:
    """Export synthetic validated datasets into multiple standard formats."""

    @staticmethod
    def to_csv(records: List[Dict[str, Any]]) -> str:
        """Export records as CSV string."""
        df = pd.DataFrame(records)
        return df.to_csv(index=False)

    @staticmethod
    def to_json(records: List[Dict[str, Any]], indent: int = 2) -> str:
        """Export records as pretty JSON string."""
        return json.dumps(records, indent=indent, default=str)

    @staticmethod
    def to_excel_bytes(records: List[Dict[str, Any]]) -> bytes:
        """Export records as Excel (.xlsx) binary bytes."""
        df = pd.DataFrame(records)
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="SyntheticData")
        return buffer.getvalue()

    @staticmethod
    def to_parquet_bytes(records: List[Dict[str, Any]]) -> bytes:
        """Export records as Apache Parquet binary bytes."""
        df = pd.DataFrame(records)
        buffer = io.BytesIO()
        df.to_parquet(buffer, engine="pyarrow", index=False)
        return buffer.getvalue()

    @staticmethod
    def to_sql(table_name: str, records: List[Dict[str, Any]]) -> str:
        """Generate SQL CREATE TABLE and INSERT statements."""
        if not records:
            return ""

        df = pd.DataFrame(records)
        clean_table = table_name.replace("-", "_").lower()

        # Generate column definitions
        col_defs = []
        for col in df.columns:
            dtype = df[col].dtype
            if "int" in str(dtype):
                sql_type = "BIGINT"
            elif "float" in str(dtype):
                sql_type = "DOUBLE PRECISION"
            elif "bool" in str(dtype):
                sql_type = "BOOLEAN"
            else:
                sql_type = "TEXT"
            col_defs.append(f"    {col} {sql_type}")

        create_stmt = f"CREATE TABLE IF NOT EXISTS {clean_table} (\n" + ",\n".join(col_defs) + "\n);\n\n"

        # Generate batch INSERT statements
        insert_statements = []
        cols = ", ".join(df.columns)

        for _, row in df.iterrows():
            vals = []
            for val in row:
                if pd.isna(val):
                    vals.append("NULL")
                elif isinstance(val, (int, float)):
                    vals.append(str(val))
                elif isinstance(val, bool):
                    vals.append("TRUE" if val else "FALSE")
                else:
                    escaped = str(val).replace("'", "''")
                    vals.append(f"'{escaped}'")
            insert_statements.append(f"INSERT INTO {clean_table} ({cols}) VALUES ({', '.join(vals)});")

        return create_stmt + "\n".join(insert_statements)

