"use client";

import React, { useState } from "react";
import {
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  Info,
  Layers,
  ChevronDown,
  ChevronUp,
} from "lucide-react";

interface ValidationCenterViewProps {
  report: any;
}

export default function ValidationCenterView({ report }: ValidationCenterViewProps) {
  const [openLayer, setOpenLayer] = useState<number | null>(null);

  if (!report) {
    return (
      <div className="text-center py-24 max-w-xl mx-auto space-y-3 font-mono">
        <ShieldCheck className="w-10 h-10 text-zinc-600 mx-auto" />
        <h2 className="text-sm font-bold text-white uppercase tracking-wider">No Validation Report Available</h2>
        <p className="text-xs text-zinc-400">
          Generate a dataset or select one from the <strong>Dataset Library</strong> to inspect its 6-layer research validation analysis.
        </p>
      </div>
    );
  }

  const qs = report.quality_scores || {
    structural_score: 100,
    statistical_score: 100,
    relational_score: 100,
    domain_score: 100,
    privacy_score: 100,
    utility_score: 100,
    overall_health: 100,
  };

  const layers: any[] = report.layers || [];

  return (
    <div className="space-y-8 max-w-6xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3 font-mono">
          <span>VALIDATION CENTER</span>
          <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-zinc-900 text-zinc-300 border border-zinc-700">
            6-LAYER RESEARCH SUITE
          </span>
        </h1>
        <p className="text-xs text-zinc-400 mt-1 font-mono">
          Evidence-based structural, statistical, relational, physical domain, privacy, and ML utility verification.
        </p>
      </div>

      {/* Intrinsic vs Reference-Based Disclosure Callout */}
      <div className="p-4 rounded-lg bg-zinc-950 border border-zinc-800 text-xs text-zinc-300 space-y-1.5 font-mono">
        <div className="flex items-center gap-2 font-semibold text-white uppercase">
          <Info className="w-4 h-4 text-white" />
          <span>Scientific Protocol Disclosure: {report.validation_type}</span>
        </div>
        <p className="text-zinc-400 leading-relaxed text-[11px]">
          Without empirical reference datasets, all assessments strictly test internal mathematical consistency, physical laws, and theoretical distribution plausibility. Real-world distribution drift and differential privacy leakage require ground-truth reference uploads per NIST SP 800-226 guidance.
        </p>
      </div>

      {/* 6-Layer Scorecard Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-7 gap-3 font-mono">
        {[
          { label: "Structural", score: qs.structural_score },
          { label: "Statistical", score: qs.statistical_score },
          { label: "Relational", score: qs.relational_score },
          { label: "Domain Laws", score: qs.domain_score },
          { label: "Privacy", score: qs.privacy_score },
          { label: "ML Utility", score: qs.utility_score },
          { label: "Health Index", score: qs.overall_health, highlight: true },
        ].map((item, idx) => (
          <div
            key={idx}
            className={`p-3.5 rounded-lg border text-center ${
              item.highlight
                ? "bg-zinc-900 border-white ring-1 ring-white"
                : "bg-zinc-950 border-zinc-800"
            }`}
          >
            <div className="text-2xl font-bold text-white">
              {item.score}%
            </div>
            <div className="text-[10px] font-semibold text-zinc-400 mt-1 uppercase tracking-wider">
              {item.label}
            </div>
          </div>
        ))}
      </div>

      {/* Detailed Layer Breakdown */}
      <div className="space-y-4 font-mono">
        <h2 className="text-xs font-semibold text-white uppercase tracking-wider">Independent Layer Diagnostics</h2>

        {layers.map((layer, idx) => {
          const isOpen = openLayer === idx || !layer.passed;
          return (
            <div
              key={idx}
              className="bg-zinc-950 border border-zinc-800 rounded-lg overflow-hidden"
            >
              <button
                onClick={() => setOpenLayer(isOpen ? null : idx)}
                className="w-full p-4 flex items-center justify-between text-left hover:bg-zinc-900 transition"
              >
                <div className="flex items-center gap-3">
                  {layer.passed ? (
                    <CheckCircle2 className="w-4 h-4 text-white flex-shrink-0" />
                  ) : (
                    <AlertTriangle className="w-4 h-4 text-zinc-400 flex-shrink-0" />
                  )}
                  <div>
                    <span className="font-semibold text-xs text-white">{layer.layer_name}</span>
                    <span className="ml-3 text-[11px] text-zinc-400">
                      ({layer.passed_checks} / {layer.total_checks} assertions satisfied)
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  <span
                    className={`text-[11px] px-2.5 py-0.5 rounded font-mono ${
                      layer.passed
                        ? "bg-zinc-900 text-white border border-zinc-700"
                        : "bg-white text-black font-semibold"
                    }`}
                  >
                    Score: {layer.score}%
                  </span>
                  {isOpen ? <ChevronUp className="w-4 h-4 text-zinc-400" /> : <ChevronDown className="w-4 h-4 text-zinc-400" />}
                </div>
              </button>

              {isOpen && (
                <div className="p-4 border-t border-zinc-800 bg-black space-y-3 text-xs">
                  {layer.failures && layer.failures.length > 0 ? (
                    <div className="space-y-2">
                      <span className="font-semibold text-white uppercase text-[11px]">Flagged Findings:</span>
                      <ul className="space-y-1 list-disc list-inside text-zinc-300 text-[11px]">
                        {layer.failures.map((f: string, fi: number) => (
                          <li key={fi}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  ) : (
                    <p className="text-white flex items-center gap-1.5 text-[11px]">
                      <CheckCircle2 className="w-3.5 h-3.5 text-white" />
                      <span>All layer assertions, bounds, and relational dependencies satisfied.</span>
                    </p>
                  )}

                  {layer.diagnostics && (
                    <div className="pt-2">
                      <span className="text-zinc-500 block mb-1 text-[10px] uppercase">Diagnostic Metrics:</span>
                      <pre className="p-2.5 rounded bg-zinc-950 text-zinc-300 font-mono text-[11px] overflow-x-auto border border-zinc-800">
                        {JSON.stringify(layer.diagnostics, null, 2)}
                      </pre>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
