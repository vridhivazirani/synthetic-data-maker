# ⚡ Validated Synthetic Data Maker
# 🌌 Universal Synthetic Data Intelligence Platform

A synthetic data generator that transforms plain-English natural language descriptions into strictly validated datasets using dynamic Pydantic v2 schemas and self-healing retry pipelines.
A research-grade, domain-independent synthetic data engineering platform that transforms natural language prompts into structurally, statistically, and logically validated datasets using dynamic schemas, mathematical constraint solvers, and a 6-layer research validation engine.

---

## ✨ Features
## 🏛️ System Architecture

- **Natural Language to Schema**: Describe your dataset in conversational English (e.g., *"100 e-commerce orders with total, subtotal, and tax where total >= subtotal"*).
- **Dynamic Pydantic v2 Models**: Translates prompt constraints, data types, enums, regex patterns, and cross-field logic into real Pydantic models at runtime.
- **Self-Healing Validation Loop**: Every row is strictly validated. Any invalid field triggers an automatic re-synthesis loop to repair the row until it satisfies all constraints.
- **Multi-Format Export**: 1-click downloads for **CSV**, **JSON**, **Excel (.xlsx)**, and **SQL** (`CREATE TABLE` + `INSERT` statements).
- **Two Generation Engines**:
  - **Hybrid Local Engine**: Fast, realistic generation powered by Faker and heuristic rules with **zero API keys required**.
  - **LLM-Assisted Engine**: Plug in Gemini or OpenAI API keys to parse highly nuanced domain constraints and custom schemas.
- **Interactive Web App & CLI**: Use the sleek Streamlit UI or integrate directly via the terminal and Python API.
```
USER INTERFACE
Domain Prompt · Dual Generation Mode (Automatic vs AI-Guided) · Dataset Size · Seed
       │
AI INTELLIGENCE LAYER
Domain Intelligence Engine (Classification, Subdomains, Entities, Category Suggestions)
       │
UNIVERSAL SCHEMA ENGINE
Dynamic Column Specs, Physical Units, Distributions, Mathematical & Physical Laws
       │
HYBRID GENERATION ENGINE
Statistical Samplers (Normal, Lognormal, Beta, Exponential) + Coupled Mathematical Solvers + Faker
       │
RESEARCH-GRADE VALIDATION ENGINE (6 Independent Layers)
Layer 1: Structural · Layer 2: Statistical · Layer 3: Relational · Layer 4: Domain · Layer 5: Privacy · Layer 6: Utility
       │
OUTPUT & RESEARCH REPORT
Parquet · CSV · JSON · Excel · SQL · Evidence-Based Research Validation Report
```

---

## 🌟 Core Capabilities

1. **Universal Domain Understanding**:
   - Accepts any domain or prompt (e.g. `Space`, `Agricultural Soil`, `Quantum Computing`, `Hospital Patients`, `Cybersecurity`, `Credit Risk`).
   - Automatically derives domain taxonomy, entities, subdomains, and 4–6 suggested dataset types.
   - Works **100% offline with zero API keys** via an embedded knowledge graph, with optional zero-shot LLM classification (Gemini & OpenAI).

2. **Dual-Mode Generation**:
   - **⚡ Automatic Mode**: The platform autonomously classifies the domain, configures the optimal dataset type, plans the schema, and generates the data with zero friction.
   - **🧠 AI-Guided Mode**: The user is presented with domain-specific dataset categories (e.g., for *Space*: *Orbital Debris Tracking*, *Satellite Telemetry*, *Planetary Missions*, *Space Weather*). Users can review and adjust columns, units, distributions, and formulas in the **Schema Designer** before generation.

3. **Coupled Mathematical & Physical Laws**:
   - Interdependent variables are not generated independently. For example, in orbital debris tracking, semi-major axis $a = \text{altitude} + R_{\text{earth}}$, and orbital period $T = 2\pi \sqrt{a^3 / \mu}$ (Kepler's Third Law) are strictly enforced by the mathematical solver.

4. **Research-Grade 6-Layer Validation**:
   - **Layer 1: Structural Validation**: Column presence, data types, nullability bounds, identifier uniqueness.
   - **Layer 2: Statistical Validation**: Continuous feature moments (Mean, Median, Std Dev, Skewness, Kurtosis), distribution bounds, anomaly behavior.
   - **Layer 3: Relational & Mathematical Validation**: Cross-column formulas, physical laws, accounting rules.
   - **Layer 4: Domain & Physical Bounds**: Physical impossibilities (e.g. altitudes below Karman line, negative prices, probabilities outside $[0, 1]$).
   - **Layer 5: Privacy & Uniqueness Validation**: Exact record duplication rates, distinctness scoring, quasi-identifier disclosure risk analysis.
   - **Layer 6: Utility & ML Readiness**: Zero-variance detection, correlation stability, distribution entropy.
   - **Intrinsic vs Reference-Based Disclosure**: Transparently distinguishes internal mathematical consistency from empirical ground-truth testing (NIST SP 800-226 guidance).

5. **Multi-Format Export & Research Reports**:
   - **Apache Parquet (`.parquet`)** binary bytes via `pyarrow`.
   - **CSV**, **JSON**, **Excel (`.xlsx`)**, and **SQL** (`CREATE TABLE` + batch `INSERT` statements).
   - Comprehensive evidence-based **Research Validation Report (`.md` / `.json`)** with cryptographic reproducibility fingerprints.

---

## 🚀 Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <repo-url>
cd synthetic-data-maker

# Create and activate virtual environment
python3 -m venv .venv
# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Launch the Web Application
### 2. Launch the Studio

```bash
streamlit run streamlit_app.py
```
Open **[http://localhost:8501](http://localhost:8501)** in your browser.

The web dashboard will open in your browser at `http://localhost:8501`.

---

## 💻 CLI Usage
## 🧪 Automated Benchmark Tests

You can also generate validated datasets directly from your terminal:
Run the universal domain benchmark test suite:

```bash
# Generate 50 student records to CSV
python cli.py "50 students with student_id, full_name, email, gpa, and status (enrolled, graduated)" -o students.csv

# Generate 100 patient visits to JSON
python cli.py "100 patient records with patient_id, full_name, age, systolic_bp, and diastolic_bp" -o patients.json

# Export to SQL statements
python cli.py "50 e-commerce transactions" -o orders.sql
```

---

## 🧪 Running Automated Tests

Run the test suite with `pytest`:

```bash
pytest -v tests/
```

---

## 📁 Project Architecture

```
synthetic-data-maker/
├── app/
│   ├── __init__.py
│   ├── models.py          # FieldDefinition, SchemaDefinition, ValidationSummary
│   ├── parser.py          # Heuristic NLP parser & LLM REST client
│   ├── schema_builder.py  # Runtime dynamic Pydantic v2 model builder
│   ├── generator.py       # Hybrid synthetic data generator (Faker + rules)
│   ├── validator.py       # Pydantic validator with self-healing retry loop
│   ├── presets.py         # Industry presets (E-commerce, Healthcare, SaaS, Finance)
│   └── exporter.py        # CSV, JSON, Excel, and SQL exporters
├── tests/
│   ├── test_parser.py
│   ├── test_schema_builder.py
│   └── test_generator.py
├── cli.py                 # Command-line interface
├── streamlit_app.py       # Interactive Streamlit Web UI
└── requirements.txt       # Dependencies
```

