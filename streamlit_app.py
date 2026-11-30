"""Universal Synthetic Data Platform — Research-Grade Generation & Validation Studio."""
import time
from typing import Any, Dict, List, Optional
import pandas as pd
import streamlit as st

from app.core.types import GenerationMode, UniversalSchema
from app.evaluation.report_builder import ReportBuilder
from app.exporter import DataExporter
from app.generators.universal_generator import UniversalDataGenerator
from app.intelligence.domain_detector import UniversalDomainDetector
from app.intelligence.schema_planner import UniversalSchemaPlanner
from app.validators.six_layer_validator import SixLayerValidator


st.set_page_config(
    page_title="Universal Synthetic Data Intelligence Platform",
    page_icon="🌌",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Styling
st.markdown(
    """
    <style>
    .studio-header {
        font-size: 2.1rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #ffffff;
        font-family: monospace;
        margin-bottom: 0.2rem;
    }
    .studio-subtitle {
        font-size: 0.95rem;
        color: #a1a1aa;
        font-family: monospace;
        margin-bottom: 1.5rem;
    }
    .score-card {
        background-color: #09090b;
        border: 1px solid #27272a;
        border-radius: 8px;
        padding: 1rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.5);
        text-align: center;
        font-family: monospace;
    }
    .score-value {
        font-size: 1.7rem;
        font-weight: 700;
        color: #ffffff;
        font-family: monospace;
    }
    .score-label {
        font-size: 0.75rem;
        color: #a1a1aa;
        font-weight: 600;
        text-transform: uppercase;
        font-family: monospace;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# App Header
st.markdown('<div class="studio-header">🌌 Universal Synthetic Data Intelligence Platform</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="studio-subtitle">Domain-independent synthetic data engineering engine with autonomous domain taxonomy, dynamical mathematical laws, and research-grade 6-layer validation.</div>',
    unsafe_allow_html=True,
)

# Initialize Session State
if "domain_prompt" not in st.session_state:
    st.session_state.domain_prompt = "Space"
if "generation_mode" not in st.session_state:
    st.session_state.generation_mode = GenerationMode.GUIDED
if "detected_intelligence" not in st.session_state:
    st.session_state.detected_intelligence = None
if "selected_category_id" not in st.session_state:
    st.session_state.selected_category_id = None
if "active_schema" not in st.session_state:
    st.session_state.active_schema = None
if "generated_dataset" not in st.session_state:
    st.session_state.generated_dataset = None
if "validation_report" not in st.session_state:
    st.session_state.validation_report = None

# Sidebar Controls
st.sidebar.title("🎛️ Studio Configuration")

gen_mode_selection = st.sidebar.radio(
    "Generation Mode",
    ["🧠 AI-Guided (Explore & Customize)", "⚡ Automatic (One-Click Synthesis)"],
    index=0 if st.session_state.generation_mode == GenerationMode.GUIDED else 1,
    help="Guided mode offers domain categories and schema customization. Automatic mode configures the best default autonomously.",
)
st.session_state.generation_mode = (
    GenerationMode.GUIDED if "Guided" in gen_mode_selection else GenerationMode.AUTOMATIC
)

target_rows = st.sidebar.slider("Dataset Size (Records)", min_value=10, max_value=2500, value=100, step=10)
use_seed = st.sidebar.checkbox("Reproducible Seed", value=True)
seed_val = st.sidebar.number_input("Seed Value", value=42, step=1) if use_seed else None

st.sidebar.divider()
st.sidebar.subheader("AI Intelligence Provider")
llm_provider = st.sidebar.selectbox("Model Provider", ["Local Knowledge Graph (Zero-API)", "Google Gemini", "OpenAI"])
api_key = None
if "Google" in llm_provider:
    api_key = st.sidebar.text_input("Gemini API Key", type="password", help="Optional. Defaults to offline graph if empty.")
elif "OpenAI" in llm_provider:
    api_key = st.sidebar.text_input("OpenAI API Key", type="password", help="Optional. Defaults to offline graph if empty.")

# Main Domain Prompt Input
st.write("### 1. Data Generation Studio")
col_input, col_action = st.columns([4, 1])

with col_input:
    user_input = st.text_input(
        "Enter any domain, scientific topic, or dataset prompt:",
        value=st.session_state.domain_prompt,
        placeholder="e.g. Space, Quantum Computing, Agricultural Soil, Cybersecurity, E-Commerce, Hospital Patients...",
    )

with col_action:
    st.write(" ")
    st.write(" ")
    analyze_clicked = st.button("🔍 Analyze Domain", type="primary", use_container_width=True)

# Domain Analysis Trigger
if analyze_clicked or st.session_state.detected_intelligence is None:
    st.session_state.domain_prompt = user_input.strip() or "Space"
    intel = UniversalDomainDetector.detect_domain(st.session_state.domain_prompt, api_key=api_key)
    st.session_state.detected_intelligence = intel
    if intel.suggested_categories:
        st.session_state.selected_category_id = intel.suggested_categories[0].id
        st.session_state.active_schema = UniversalSchemaPlanner.plan_schema(
            intel,
            category=intel.suggested_categories[0],
            target_rows=target_rows,
            mode=st.session_state.generation_mode,
            seed=seed_val,
        )

intel = st.session_state.detected_intelligence

# Domain Classification Card
if intel:
    st.info(
        f"🌐 **Classified Domain:** `{intel.domain}` | "
        f"**Subdomains:** {', '.join(intel.subdomains[:4])} | "
        f"**Key Entities:** {', '.join(intel.entities[:4])} | "
        f"**Confidence:** `{int(intel.confidence_score * 100)}%`"
    )

# Mode 2: AI-Guided Dataset Selection
if st.session_state.generation_mode == GenerationMode.GUIDED and intel and intel.suggested_categories:
    st.write("#### 💡 AI-Suggested Dataset Categories for this Domain:")
    cat_cols = st.columns(min(len(intel.suggested_categories), 4))
    for idx, cat in enumerate(intel.suggested_categories[:4]):
        with cat_cols[idx]:
            is_selected = cat.id == st.session_state.selected_category_id
            st.markdown(f"**{cat.name}**")
            st.caption(cat.description)
            if st.button(
                "✓ Selected" if is_selected else f"Select {cat.name.split()[0]}",
                key=f"cat_btn_{cat.id}",
                disabled=is_selected,
                use_container_width=True,
            ):
                st.session_state.selected_category_id = cat.id
                st.session_state.active_schema = UniversalSchemaPlanner.plan_schema(
                    intel,
                    category=cat,
                    target_rows=target_rows,
                    mode=st.session_state.generation_mode,
                    seed=seed_val,
                )
                st.session_state.generated_dataset = None
                st.session_state.validation_report = None
                st.rerun()

# Module B: Interactive Schema Designer
if st.session_state.active_schema:
    schema = st.session_state.active_schema
    schema.target_row_count = target_rows
    schema.seed = seed_val

    with st.expander("🛠️ Module B: Schema Designer (Inspect Columns, Units, Physical Laws & Distributions)", expanded=True):
        st.markdown(f"**Dataset Specification:** `{schema.dataset_name}` ({schema.target_row_count} records)")
        st.caption(schema.description)

        col_table = []
        for c in schema.columns:
            dist_info = c.distribution.value
            if c.formula:
                dist_info = f"Formula: `{c.formula}`"
            elif c.min_value is not None and c.max_value is not None:
                dist_info += f" [{c.min_value} to {c.max_value}]"

            col_table.append({
                "Column Name": c.name,
                "Data Type": c.data_type.value,
                "Physical Unit": c.unit or "-",
                "Distribution / Logic": dist_info,
                "Unique": "Yes" if c.is_unique else "No",
                "Description": c.description or "-",
            })

        st.dataframe(pd.DataFrame(col_table), use_container_width=True, hide_index=True)

        if schema.constraints:
            st.write("##### 🔬 Domain-Specific Mathematical & Physical Laws Enforced:")
            for law in schema.constraints:
                st.info(f"**{law.name}** ({law.physical_law})\n\nFormula: `{law.formula}`\n\n_{law.description}_")

    # Generation Button
    gen_col1, gen_col2 = st.columns([1, 4])
    with gen_col1:
        run_generation = st.button("🚀 Generate & Validate Dataset", type="primary", use_container_width=True)

    if run_generation:
        with st.spinner("Synthesizing dataset and executing 6-layer research validation..."):
            generator = UniversalDataGenerator(seed=schema.seed)
            df = generator.generate(schema)

            validator = SixLayerValidator(schema)
            report, validated_df = validator.validate(df)

            st.session_state.generated_dataset = validated_df
            st.session_state.validation_report = report
            st.success(f"Generated {len(validated_df)} records across {len(validated_df.columns)} columns in {schema.domain}!")

# Module C, D, E: Results & Research Validation Dashboard
if st.session_state.generated_dataset is not None and st.session_state.validation_report is not None:
    df = st.session_state.generated_dataset
    report = st.session_state.validation_report
    qs = report.quality_scores

    st.divider()

    # Multidimensional Score Cards
    st.write("### 2. Validation Center: Multidimensional Research Scores")
    c1, c2, c3, c4, c5, c6, c7 = st.columns(7)

    def render_score(col, title, score, status="PASS"):
        col.markdown(
            f"""
            <div class="score-card">
                <div class="score-value">{score}%</div>
                <div class="score-label">{title}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    render_score(c1, "Layer 1: Structural", qs.structural_score)
    render_score(c2, "Layer 2: Statistical", qs.statistical_score)
    render_score(c3, "Layer 3: Relational", qs.relational_score)
    render_score(c4, "Layer 4: Domain Laws", qs.domain_score)
    render_score(c5, "Layer 5: Privacy", qs.privacy_score)
    render_score(c6, "Layer 6: Utility", qs.utility_score)
    render_score(c7, "🏆 Overall Health", qs.overall_health)

    st.caption(f"**Validation Framework:** {report.validation_type} | **Reproducibility Fingerprint:** `{report.reproducibility_fingerprint}`")

    # Explorer Tabs
    tab_preview, tab_layers, tab_moments, tab_report, tab_export = st.tabs([
        "📊 Module C: Data Explorer",
        "🛡️ Module D: 6-Layer Diagnostics",
        "📈 Statistical Moments",
        "📄 Research Validation Report",
        "📥 Module E: Export Center",
    ])

    with tab_preview:
        st.dataframe(df, use_container_width=True, height=450)
        st.caption(f"Showing {len(df)} records × {len(df.columns)} columns | Domain: {report.domain}")

    with tab_layers:
        for layer in report.layers:
            status_badge = "✅ PASS" if layer.passed else "⚠️ AUDIT"
            with st.expander(f"{status_badge} — {layer.layer_name} (Score: {layer.score}%)", expanded=not layer.passed):
                st.write(f"**Checks Passed:** {layer.passed_checks} / {layer.total_checks}")
                if layer.failures:
                    st.warning("Disclosed Findings:")
                    for f in layer.failures:
                        st.write(f"- {f}")
                else:
                    st.success("All layer constraints and mathematical assertions satisfied.")
                st.json(layer.diagnostics)

    with tab_moments:
        if report.statistical_moments:
            moments_df = pd.DataFrame(report.statistical_moments).T
            st.write("##### Numerical Feature Moments:")
            st.dataframe(moments_df, use_container_width=True)
        else:
            st.info("No continuous numerical features in this schema.")

    with tab_report:
        report_md = ReportBuilder.to_markdown(report)
        st.markdown(report_md)

    with tab_export:
        st.write("##### Download Validated Synthetic Outputs:")
        e1, e2, e3, e4, e5, e6 = st.columns(6)

        # 1. Parquet
        parquet_bytes = DataExporter.to_parquet_bytes(df.to_dict(orient="records"))
        e1.download_button(
            "📦 Parquet (.parquet)",
            data=parquet_bytes,
            file_name=f"{report.dataset_name}.parquet",
            mime="application/octet-stream",
            use_container_width=True,
        )

        # 2. CSV
        csv_str = DataExporter.to_csv(df.to_dict(orient="records"))
        e2.download_button(
            "📄 CSV (.csv)",
            data=csv_str,
            file_name=f"{report.dataset_name}.csv",
            mime="text/csv",
            use_container_width=True,
        )

        # 3. JSON
        json_str = DataExporter.to_json(df.to_dict(orient="records"))
        e3.download_button(
            "📦 JSON (.json)",
            data=json_str,
            file_name=f"{report.dataset_name}.json",
            mime="application/json",
            use_container_width=True,
        )

        # 4. Excel
        excel_bytes = DataExporter.to_excel_bytes(df.to_dict(orient="records"))
        e4.download_button(
            "📊 Excel (.xlsx)",
            data=excel_bytes,
            file_name=f"{report.dataset_name}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

        # 5. SQL
        sql_str = DataExporter.to_sql(report.dataset_name, df.to_dict(orient="records"))
        e5.download_button(
            "🗄️ SQL (.sql)",
            data=sql_str,
            file_name=f"{report.dataset_name}.sql",
            mime="text/plain",
            use_container_width=True,
        )

        # 6. Quality Report
        e6.download_button(
            "🔬 Quality Report (.md)",
            data=report_md,
            file_name=f"{report.dataset_name}_validation_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
