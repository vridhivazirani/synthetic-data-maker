"use client";

import React, { useEffect, useState } from "react";
import {
  GitCompare,
  ArrowRight,
  ShieldCheck,
  Layers,
  Database,
  CheckCircle2,
  XCircle,
} from "lucide-react";
import { listDatasets, compareDatasets } from "@/lib/api";

export default function ComparisonView() {
  const [datasets, setDatasets] = useState<any[]>([]);
  const [datasetAId, setDatasetAId] = useState("");
  const [datasetBId, setDatasetBId] = useState("");
  const [comparisonResult, setComparisonResult] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    listDatasets().then((res) => {
      const items = res.items || [];
      setDatasets(items);
      if (items.length >= 2) {
        setDatasetAId(items[0].id);
        setDatasetBId(items[1].id);
      }
    });
  }, []);

  const handleCompare = async () => {
    if (!datasetAId || !datasetBId) return;
    try {
      setLoading(true);
      setErrorMsg(null);
      const res = await compareDatasets(datasetAId, datasetBId);
      setComparisonResult(res);
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to compare datasets");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8 max-w-6xl mx-auto font-mono">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3">
          <span>DATASET COMPARISON</span>
          <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-zinc-900 text-zinc-300 border border-zinc-700">
            DIFF & DRIFT ANALYZER
          </span>
        </h1>
        <p className="text-xs text-zinc-400 mt-1">
          Compare schema definitions, feature cardinality, distributions, and 6-layer validation scores.
        </p>
      </div>

      {/* Selectors Bar */}
      <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-center">
          <div>
            <label className="block text-[11px] font-semibold text-zinc-400 mb-1.5 uppercase tracking-wider">
              Dataset A (Baseline)
            </label>
            <select
              value={datasetAId}
              onChange={(e) => setDatasetAId(e.target.value)}
              className="w-full bg-black border border-zinc-800 rounded p-2 text-xs text-white focus:outline-none focus:border-white"
            >
              {datasets.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} ({d.domain}) — {d.record_count} rows
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-zinc-400 mb-1.5 uppercase tracking-wider">
              Dataset B (Comparison)
            </label>
            <select
              value={datasetBId}
              onChange={(e) => setDatasetBId(e.target.value)}
              className="w-full bg-black border border-zinc-800 rounded p-2 text-xs text-white focus:outline-none focus:border-white"
            >
              {datasets.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} ({d.domain}) — {d.record_count} rows
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-4 flex justify-end">
          <button
            onClick={handleCompare}
            disabled={loading || !datasetAId || !datasetBId}
            className="px-4 py-2 rounded bg-white hover:bg-zinc-200 text-black text-xs font-semibold shadow-sm transition flex items-center gap-1.5 disabled:opacity-50"
          >
            {loading ? (
              <div className="w-3 h-3 border-2 border-black border-t-transparent rounded-full animate-spin" />
            ) : (
              <GitCompare className="w-3.5 h-3.5" />
            )}
            <span>Execute Comparison</span>
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 bg-zinc-950 border border-zinc-700 text-white rounded text-xs">
          {errorMsg}
        </div>
      )}

      {/* Comparison Results */}
      {comparisonResult && (
        <div className="space-y-6">
          {/* High-Level Delta Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5 space-y-3">
              <span className="text-[10px] uppercase font-semibold text-zinc-400">Baseline Dataset</span>
              <h3 className="text-sm font-bold text-white">{comparisonResult.dataset_a.name}</h3>
              <div className="grid grid-cols-2 gap-2 text-xs text-zinc-300">
                <div>Domain: <strong className="text-white">{comparisonResult.dataset_a.domain}</strong></div>
                <div>Records: <strong className="text-white">{comparisonResult.dataset_a.record_count}</strong></div>
                <div>Features: <strong className="text-white">{comparisonResult.dataset_a.column_count}</strong></div>
                <div>Quality Score: <strong className="text-white font-bold">{comparisonResult.dataset_a.scores.overall_health}%</strong></div>
              </div>
            </div>

            <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5 space-y-3">
              <span className="text-[10px] uppercase font-semibold text-zinc-400">Comparison Dataset</span>
              <h3 className="text-sm font-bold text-white">{comparisonResult.dataset_b.name}</h3>
              <div className="grid grid-cols-2 gap-2 text-xs text-zinc-300">
                <div>Domain: <strong className="text-white">{comparisonResult.dataset_b.domain}</strong></div>
                <div>Records: <strong className="text-white">{comparisonResult.dataset_b.record_count}</strong></div>
                <div>Features: <strong className="text-white">{comparisonResult.dataset_b.column_count}</strong></div>
                <div>Quality Score: <strong className="text-white font-bold">{comparisonResult.dataset_b.scores.overall_health}%</strong></div>
              </div>
            </div>
          </div>

          {/* Schema Diff */}
          <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
            <h3 className="text-xs font-semibold text-white uppercase tracking-wider mb-3">Feature Intersections</h3>
            <div className="grid grid-cols-3 gap-3 text-xs">
              <div className="p-3 rounded bg-black border border-zinc-800">
                <span className="text-zinc-400 block text-[10px] uppercase">Common Columns</span>
                <span className="text-white font-bold text-base">{comparisonResult.schema_diff.common_columns.length}</span>
              </div>
              <div className="p-3 rounded bg-black border border-zinc-800">
                <span className="text-zinc-400 block text-[10px] uppercase">Unique to A</span>
                <span className="text-white font-bold text-base">{comparisonResult.schema_diff.only_in_a.length}</span>
              </div>
              <div className="p-3 rounded bg-black border border-zinc-800">
                <span className="text-zinc-400 block text-[10px] uppercase">Unique to B</span>
                <span className="text-white font-bold text-base">{comparisonResult.schema_diff.only_in_b.length}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
