"""Command-line interface for generating validated synthetic datasets."""
import argparse
import sys
from app.exporter import DataExporter
from app.generator import SyntheticDataGenerator
from app.parser import parse_prompt_heuristic, parse_prompt_with_llm
from app.validator import DataValidator


def main():
    parser = argparse.ArgumentParser(
        description="Generate validated synthetic data from a natural language prompt."
    )
    parser.add_argument("prompt", type=str, help="Natural language description of dataset")
    parser.add_argument("-n", "--rows", type=int, default=None, help="Number of rows to generate")
    parser.add_argument("-o", "--output", type=str, default="output.csv", help="Output file path (.csv, .json, .xlsx, .sql)")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")
    parser.add_argument("--api-key", type=str, default=None, help="LLM API key (optional)")
    parser.add_argument("--provider", type=str, default="gemini", choices=["gemini", "openai"])

    args = parser.parse_args()

    print(f"⚡ Parsing prompt: '{args.prompt}'...")
    if args.api_key:
        schema = parse_prompt_with_llm(args.prompt, api_key=args.api_key, provider=args.provider)
    else:
        schema = parse_prompt_heuristic(args.prompt)

    if args.rows:
        schema.target_row_count = args.rows

    print(f"📋 Inferred Schema: '{schema.dataset_name}' with {len(schema.fields)} fields and {len(schema.cross_field_rules)} rules.")
    print(f"🎲 Generating {schema.target_row_count} records...")

    gen = SyntheticDataGenerator(seed=args.seed)
    raw = gen.generate_dataset(schema, row_count=schema.target_row_count)

    print("🛡️ Validating with dynamic Pydantic schema and self-healing repair loop...")
    val = DataValidator(schema)
    validated, results, summary = val.validate_and_repair(raw)

    print(f"✅ Finished! Valid: {summary.valid_rows}/{summary.total_rows} ({summary.pass_rate}%), Repaired: {summary.repaired_rows}")

    out = args.output.lower()
    if out.endswith(".json"):
        content = DataExporter.to_json(validated)
        with open(args.output, "w") as f:
            f.write(content)
    elif out.endswith(".xlsx"):
        b = DataExporter.to_excel_bytes(validated)
        with open(args.output, "wb") as f:
            f.write(b)
    elif out.endswith(".sql"):
        sql = DataExporter.to_sql(schema.dataset_name, validated)
        with open(args.output, "w") as f:
            f.write(sql)
    else:
        csv_text = DataExporter.to_csv(validated)
        with open(args.output, "w") as f:
            f.write(csv_text)

    print(f"📁 Saved to {args.output}")


if __name__ == "__main__":
    main()

