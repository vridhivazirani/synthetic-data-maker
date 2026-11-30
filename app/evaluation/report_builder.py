"""Research Validation Report Builder: Generates comprehensive Markdown and JSON reports."""
from __future__ import annotations

import json
from app.core.types import ResearchValidationReport


class ReportBuilder:
    """Builds evidence-based research validation reports for synthetic datasets."""

    @staticmethod
    def to_markdown(report: ResearchValidationReport) -> str:
        qs = report.quality_scores
        lines = [
            f"# 🔬 Synthetic Data Research Validation Report",
            f"**Dataset Name:** `{report.dataset_name}`  ",
            f"**Domain:** {report.domain} | **Subdomain:** {report.subdomain}  ",
            f"**Record Count:** {report.record_count} | **Generation Seed:** `{report.seed}`  ",
            f"**Generation Mode:** {report.generation_mode.capitalize()}  ",
            f"**Validation Framework:** {report.validation_type}  ",
            f"**Reproducibility Fingerprint:** `{report.reproducibility_fingerprint}`  ",
            f"**Timestamp:** {report.generation_timestamp}  ",
            "",
            "---",
            "",
            "## 📊 Multidimensional Quality Scores",
            "",
            "| Validation Dimension | Health Score | Status | Description |",
            "| :--- | :---: | :---: | :--- |",
            f"| **Layer 1: Structural Integrity** | **{qs.structural_score}%** | {'✅ PASS' if qs.structural_score >= 90 else '⚠️ WARNING'} | Type consistency, nullability bounds, uniqueness |",
            f"| **Layer 2: Statistical Credibility** | **{qs.statistical_score}%** | {'✅ PASS' if qs.statistical_score >= 90 else '⚠️ WARNING'} | Distribution moment sanity, bounds, skewness, outliers |",
            f"| **Layer 3: Relational & Mathematical** | **{qs.relational_score}%** | {'✅ PASS' if qs.relational_score >= 90 else '⚠️ WARNING'} | Cross-column formulas, physical laws, accounting rules |",
            f"| **Layer 4: Domain & Physical Bounds** | **{qs.domain_score}%** | {'✅ PASS' if qs.domain_score >= 90 else '⚠️ WARNING'} | Scientific limits, non-negative quantities, unit validity |",
            f"| **Layer 5: Privacy & Uniqueness** | **{qs.privacy_score}%** | {'✅ PASS' if qs.privacy_score >= 90 else '⚠️ WARNING'} | Exact record duplication, identity disclosure risk |",
            f"| **Layer 6: Utility & ML Readiness** | **{qs.utility_score}%** | {'✅ PASS' if qs.utility_score >= 90 else '⚠️ WARNING'} | Feature variance, correlation entropy, degeneracy check |",
            f"| **🏆 Overall Data Health** | **{qs.overall_health}%** | {'✅ EXCELLENT' if qs.overall_health >= 90 else '⚠️ REVIEW'} | Weighted holistic quality index |",
            "",
            "---",
            "",
            "## 🔬 Six-Layer Validation Findings",
            "",
        ]

        for layer in report.layers:
            status_icon = "✅" if layer.passed else "⚠️"
            lines.append(f"### {status_icon} {layer.layer_name} (Score: {layer.score}%)")
            lines.append(f"- **Checks Performed:** {layer.passed_checks} / {layer.total_checks} passed")
            if layer.failures:
                lines.append("- **Disclosed Issues:**")
                for f in layer.failures:
                    lines.append(f"  - ⚠️ {f}")
            else:
                lines.append("- **Findings:** All constraints and mathematical assertions satisfied.")
            if layer.diagnostics:
                lines.append(f"- **Diagnostics:** `{layer.diagnostics}`")
            lines.append("")

        if report.statistical_moments:
            lines.append("---")
            lines.append("## 📈 Statistical Moments Summary")
            lines.append("")
            lines.append("| Column | Mean | Median | Std Dev | Skewness | Kurtosis |")
            lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")
            for col, m in report.statistical_moments.items():
                lines.append(f"| `{col}` | {m.get('mean', '-')} | {m.get('median', '-')} | {m.get('std_dev', '-')} | {m.get('skewness', '-')} | {m.get('kurtosis', '-')} |")
            lines.append("")

        lines.append("---")
        lines.append("## 🛡️ Scientific Disclosures & Methodological Notes")
        lines.append(
            "> [!NOTE]\n"
            "> **Intrinsic vs Reference-Based Validation:** When generating synthetic data from natural language "
            "without an empirical reference dataset, all statistical, relational, and domain evaluations measure "
            "internal mathematical consistency, physical law satisfaction, and theoretical distribution plausibility. "
            "Empirical fidelity metrics (e.g. Wasserstein distance, KS-tests against ground truth) and differential "
            "privacy leakage guarantees require uploading an actual empirical source dataset."
        )
        return "\n".join(lines)

    @staticmethod
    def to_json(report: ResearchValidationReport) -> str:
        return report.model_dump_json(indent=2)

