"use client";

import React, { useState } from "react";
import {
  Sparkles,
  Bot,
  Zap,
  Sliders,
  Play,
  ArrowRight,
  Database,
  CheckCircle2,
  AlertCircle,
} from "lucide-react";
import {
  understandDomain,
  planSchema,
  generateDataset,
  DomainIntelligence,
  UniversalSchema,
} from "@/lib/api";

interface GenerationStudioViewProps {
  onDatasetGenerated: (result: any) => void;
  onNavigateToSchema: (schema: UniversalSchema) => void;
}

export default function GenerationStudioView({
  onDatasetGenerated,
  onNavigateToSchema,
}: GenerationStudioViewProps) {
  const [prompt, setPrompt] = useState("Space");
  const [mode, setMode] = useState<"automatic" | "guided">("guided");
  const [recordCount, setRecordCount] = useState(100);
  const [seed, setSeed] = useState<number | undefined>(42);

  const [loading, setLoading] = useState(false);
  const [intelligence, setIntelligence] = useState<DomainIntelligence | null>(null);
  const [selectedCategoryId, setSelectedCategoryId] = useState<string | null>(null);
  const [activeSchema, setActiveSchema] = useState<UniversalSchema | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Quick Prompt Chips
  const promptExamples = [
    "Space",
    "Orbital Debris Tracking with altitude and Keplerian period",
    "Clinical Inpatient Hospital Encounters with vital signs",
    "Financial Fraud Detection and Card Transactions",
    "Precision Agriculture and Crop Yield Sensors",
    "Superconducting Quantum Qubit Coherence Limits",
  ];

  const handleAnalyze = async (promptText = prompt) => {
    if (!promptText.trim()) return;
    try {
      setLoading(true);
      setErrorMsg(null);
      const intel = await understandDomain(promptText);
      setIntelligence(intel);

      if (intel.suggested_categories.length > 0) {
        const defaultCat = intel.suggested_categories[0];
        setSelectedCategoryId(defaultCat.id);
        const schema = await planSchema({
          domain: intel.domain,
          category_id: defaultCat.id,
          prompt: promptText,
          target_rows: recordCount,
          generation_mode: mode,
          seed,
        });
        setActiveSchema(schema);
      }
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to analyze domain");
    } finally {
      setLoading(false);
    }
  };

  const handleSelectCategory = async (catId: string) => {
    if (!intelligence) return;
    try {
      setLoading(true);
      setSelectedCategoryId(catId);
      const schema = await planSchema({
        domain: intelligence.domain,
        category_id: catId,
        prompt,
        target_rows: recordCount,
        generation_mode: mode,
        seed,
      });
      setActiveSchema(schema);
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to update category schema");
    } finally {
      setLoading(false);
    }
  };

  const handleGenerate = async () => {
    if (!activeSchema) return;
    try {
      setLoading(true);
      setErrorMsg(null);
      activeSchema.target_row_count = recordCount;
      activeSchema.seed = seed;

      const result = await generateDataset({
        schema_spec: activeSchema,
        target_rows: recordCount,
        seed,
        generation_mode: mode,
      });

      onDatasetGenerated(result);
    } catch (err: any) {
      setErrorMsg(err.message || "Dataset generation failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3">
          <span>DATA GENERATION STUDIO</span>
          <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-zinc-900 text-zinc-300 border border-zinc-700">
            SYNTHESIS ENGINE
          </span>
        </h1>
        <p className="text-xs text-zinc-400 mt-1">
          Describe any domain or topic — SYNTHIQ configures dynamic schemas, mathematical constraints, and executes 6-layer research validation.
        </p>
      </div>

      {/* Main Input Card */}
      <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-6 space-y-6">
        {/* Mode Selector */}
        <div className="flex items-center justify-between border-b border-zinc-800 pb-4">
          <span className="text-xs font-mono uppercase text-zinc-400 tracking-wider">
            Generation Workflow
          </span>
          <div className="flex bg-black p-1 rounded border border-zinc-800">
            <button
              onClick={() => setMode("guided")}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs transition ${
                mode === "guided"
                  ? "bg-white text-black font-semibold shadow"
                  : "text-zinc-400 hover:text-white"
              }`}
            >
              <Bot className="w-3.5 h-3.5" />
              <span>AI-Guided Mode</span>
            </button>
            <button
              onClick={() => setMode("automatic")}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-xs transition ${
                mode === "automatic"
                  ? "bg-white text-black font-semibold shadow"
                  : "text-zinc-400 hover:text-white"
              }`}
            >
              <Zap className="w-3.5 h-3.5" />
              <span>Automatic Mode</span>
            </button>
          </div>
        </div>

        {/* Input Text Area */}
        <div className="space-y-3">
          <label className="block text-xs font-mono uppercase text-zinc-300">
            Natural Language Domain / Dataset Specification
          </label>
          <div className="relative">
            <input
              type="text"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleAnalyze()}
              placeholder="e.g. Space, Quantum Computing, Agricultural Soil, Cybersecurity, Patient Encounters..."
              className="w-full bg-black border border-zinc-800 rounded px-4 py-3 text-white placeholder-zinc-500 text-xs font-mono focus:outline-none focus:border-white focus:ring-1 focus:ring-white transition"
            />
            <button
              onClick={() => handleAnalyze()}
              disabled={loading}
              className="absolute right-2 top-2 px-3 py-1.5 rounded bg-white hover:bg-zinc-200 text-black text-xs font-semibold transition flex items-center gap-1.5 disabled:opacity-50"
            >
              <Sparkles className="w-3 h-3" />
              <span>Analyze</span>
            </button>
          </div>

          {/* Example prompt chips */}
          <div className="flex flex-wrap items-center gap-2 pt-1">
            <span className="text-[11px] text-zinc-400 font-mono">Quick suggestions:</span>
            {promptExamples.map((ex, i) => (
              <button
                key={i}
                onClick={() => {
                  setPrompt(ex);
                  handleAnalyze(ex);
                }}
                className="text-[11px] font-mono px-2 py-0.5 rounded bg-zinc-900 border border-zinc-800 text-zinc-400 hover:text-white hover:border-zinc-600 transition"
              >
                {ex}
              </button>
            ))}
          </div>
        </div>

        {/* Parameters: Sizing and Seed */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-5 pt-3 border-t border-zinc-800">
          <div>
            <div className="flex justify-between text-xs font-mono text-zinc-300 mb-1.5">
              <span>Record Count</span>
              <span className="text-white font-bold">{recordCount.toLocaleString()} rows</span>
            </div>
            <input
              type="range"
              min="10"
              max="2000"
              step="10"
              value={recordCount}
              onChange={(e) => setRecordCount(parseInt(e.target.value))}
              className="w-full accent-white"
            />
          </div>

          <div>
            <div className="flex justify-between text-xs font-mono text-zinc-300 mb-1.5">
              <span>Reproducible PRNG Seed</span>
              <span className="text-zinc-400">{seed ? `Seed: ${seed}` : "Random"}</span>
            </div>
            <input
              type="number"
              value={seed || ""}
              onChange={(e) => setSeed(e.target.value ? parseInt(e.target.value) : undefined)}
              placeholder="e.g. 42"
              className="w-full bg-black border border-zinc-800 rounded px-3 py-1.5 text-xs text-white font-mono"
            />
          </div>
        </div>
      </div>

      {/* Error Banner */}
      {errorMsg && (
        <div className="p-3 rounded bg-zinc-950 border border-zinc-700 text-white text-xs font-mono flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Domain Intelligence Insights */}
      {intelligence && (
        <div className="space-y-6">
          <div className="p-4 rounded-lg bg-zinc-950 border border-zinc-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <span className="text-[11px] uppercase tracking-wider text-zinc-400 font-mono font-semibold">
                Domain Recognized
              </span>
              <h3 className="text-base font-bold text-white font-mono mt-0.5">{intelligence.domain}</h3>
              <p className="text-xs text-zinc-400 mt-0.5">
                Subdomains: {intelligence.subdomains.join(", ")}
              </p>
            </div>
            <div className="text-right">
              <span className="text-xs text-zinc-400 font-mono">Confidence</span>
              <div className="text-base font-bold text-white font-mono">
                {Math.round(intelligence.confidence_score * 100)}%
              </div>
            </div>
          </div>

          {/* Category Selection Cards in Guided Mode */}
          {mode === "guided" && intelligence.suggested_categories.length > 0 && (
            <div className="space-y-3">
              <h3 className="text-xs font-mono uppercase text-zinc-300">
                Select a Dataset Category:
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {intelligence.suggested_categories.map((cat) => {
                  const isSelected = cat.id === selectedCategoryId;
                  return (
                    <button
                      key={cat.id}
                      onClick={() => handleSelectCategory(cat.id)}
                      className={`text-left p-4 rounded-lg border transition-all ${
                        isSelected
                          ? "bg-zinc-900 border-white ring-1 ring-white"
                          : "bg-zinc-950 border-zinc-800 hover:border-zinc-700"
                      }`}
                    >
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="font-semibold text-xs text-white">{cat.name}</span>
                        {isSelected && <CheckCircle2 className="w-3.5 h-3.5 text-white" />}
                      </div>
                      <p className="text-xs text-zinc-400 line-clamp-2 mb-3">{cat.description}</p>
                      <div className="flex flex-wrap gap-1">
                        {cat.suggested_columns.slice(0, 4).map((col, ci) => (
                          <span
                            key={ci}
                            className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-black text-zinc-400 border border-zinc-800"
                          >
                            {col}
                          </span>
                        ))}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Action Row: Schema Preview & Generate */}
          {activeSchema && (
            <div className="p-5 rounded-lg bg-zinc-950 border border-zinc-800 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <span className="text-xs text-zinc-400 font-mono">Engineered Schema</span>
                <h4 className="font-bold text-white text-sm font-mono mt-0.5">{activeSchema.dataset_name}</h4>
                <p className="text-xs text-zinc-400 mt-0.5">
                  {activeSchema.columns.length} columns configured with physical bounds & relational laws
                </p>
              </div>

              <div className="flex items-center gap-3">
                <button
                  onClick={() => onNavigateToSchema(activeSchema)}
                  className="px-3.5 py-2 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-white text-xs font-medium transition flex items-center gap-1.5"
                >
                  <Sliders className="w-3 h-3" />
                  <span>Customize Schema</span>
                </button>
                <button
                  onClick={handleGenerate}
                  disabled={loading}
                  className="px-4 py-2 rounded bg-white hover:bg-zinc-200 text-black text-xs font-semibold shadow-sm transition flex items-center gap-1.5 disabled:opacity-50"
                >
                  {loading ? (
                    <div className="w-3 h-3 border-2 border-black border-t-transparent rounded-full animate-spin" />
                  ) : (
                    <Play className="w-3 h-3 fill-current" />
                  )}
                  <span>Generate & Validate</span>
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
