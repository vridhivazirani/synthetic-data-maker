"use client";

import React, { useState, useEffect } from "react";
import { Stethoscope, CheckCircle2, AlertTriangle, ShieldAlert, Wrench, RefreshCw, Sparkles, Database, AlertCircle } from "lucide-react";
import { diagnoseDataset, repairDataset, listDatasets, getDataset } from "@/lib/api";

interface QualityDoctorProps {
  currentDataset?: any;
  onDatasetRepaired?: (repairedRecords: any[]) => void;
}

export default function QualityDoctorView({ currentDataset, onDatasetRepaired }: QualityDoctorProps) {
  const [datasets, setDatasets] = useState<any[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState<string>("");
  const [loadedDataset, setLoadedDataset] = useState<any>(currentDataset || null);
  const [loading, setLoading] = useState(false);
  const [diagnosis, setDiagnosis] = useState<any>(null);
  const [repairResult, setRepairResult] = useState<any>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    listDatasets().then((res) => {
      const items = res.items || [];
      setDatasets(items);
      if (currentDataset && currentDataset.records && currentDataset.records.length > 0) {
        setLoadedDataset(currentDataset);
        setSelectedDatasetId(currentDataset.dataset_id || currentDataset.id || (items[0]?.id || ""));
      } else if (items.length > 0) {
        setSelectedDatasetId(items[0].id);
        getDataset(items[0].id).then((ds) => setLoadedDataset(ds));
      }
    });
  }, [currentDataset]);

  const handleDatasetChange = async (id: string) => {
    setSelectedDatasetId(id);
    setDiagnosis(null);
    setRepairResult(null);
    try {
      setLoading(true);
      const ds = await getDataset(id);
      setLoadedDataset(ds);
    } catch (e: any) {
      setErrorMsg("Failed to switch dataset: " + e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRunDiagnosis = async () => {
    if (!loadedDataset?.records || loadedDataset.records.length === 0) {
      setErrorMsg("Please generate or select a valid dataset first.");
      return;
    }

    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await diagnoseDataset(selectedDatasetId, loadedDataset.records);
      setDiagnosis(res);
      setRepairResult(null);
    } catch (e: any) {
      setErrorMsg("Diagnosis failed: " + e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleApplyRepair = async () => {
    if (!loadedDataset?.records || loadedDataset.records.length === 0) return;

    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await repairDataset(selectedDatasetId, loadedDataset.records);
      setRepairResult(res);
      if (onDatasetRepaired && res.repaired_records) {
        onDatasetRepaired(res.repaired_records);
      }
      setLoadedDataset({ ...loadedDataset, records: res.repaired_records });
    } catch (e: any) {
      setErrorMsg("Repair failed: " + e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800 pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2 font-mono">
            <Stethoscope className="w-6 h-6 text-white" />
            DATA QUALITY DOCTOR & SELF-HEALING ENGINE
          </h1>
          <p className="text-zinc-400 text-xs mt-1 font-mono">
            Automated diagnostic scanner and self-healing repair loop for anomalies, extreme outliers, non-negativity breaches, and missing values.
          </p>
        </div>

        <button
          onClick={handleRunDiagnosis}
          disabled={loading || !loadedDataset?.records}
          className="flex items-center gap-2 bg-white hover:bg-zinc-200 disabled:opacity-50 text-black font-semibold px-4 py-2 rounded text-xs transition-colors shadow-sm font-mono"
        >
          {loading ? (
            <>
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              Scanning Dataset...
            </>
          ) : (
            <>
              <Stethoscope className="w-3.5 h-3.5" />
              Run Health Inspection
            </>
          )}
        </button>
      </div>

      {/* Dataset Selection Ribbon */}
      <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 flex flex-wrap items-center justify-between gap-4 font-mono">
        <div className="flex items-center gap-3">
          <Database className="w-4 h-4 text-zinc-400" />
          <span className="text-xs text-zinc-400 uppercase">Target Inspection Corpus:</span>
          {datasets.length > 0 ? (
            <select
              value={selectedDatasetId}
              onChange={(e) => handleDatasetChange(e.target.value)}
              className="bg-black border border-zinc-700 text-white text-xs px-3 py-1.5 rounded font-mono focus:border-white focus:outline-none"
            >
              {datasets.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} ({d.domain}) — {d.record_count} rows
                </option>
              ))}
            </select>
          ) : (
            <span className="text-xs text-zinc-500">Loading repositories...</span>
          )}
        </div>

        {loadedDataset && (
          <div className="flex items-center gap-3 text-xs text-zinc-400 font-mono">
            <span>{loadedDataset.records?.length || loadedDataset.record_count || 0} Records</span>
            <span>•</span>
            <span>{loadedDataset.domain || "Universal"}</span>
          </div>
        )}
      </div>

      {errorMsg && (
        <div className="p-3 bg-zinc-950 border border-zinc-700 text-white rounded text-xs font-mono flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {diagnosis ? (
        <div className="space-y-6">
          {/* Health Score Overview */}
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 font-mono">
            <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4">
              <span className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1">
                Health Score
              </span>
              <div className="text-3xl font-bold text-white">{diagnosis.overall_health_score}%</div>
              <span className="text-[10px] text-zinc-400">Multi-layer diagnostic index</span>
            </div>

            <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4">
              <span className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1">
                Total Issues
              </span>
              <div className="text-3xl font-bold text-white">{diagnosis.issues_count}</div>
              <span className="text-[10px] text-zinc-400">Diagnosed anomalies</span>
            </div>

            <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4">
              <span className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1">
                Critical Breaches
              </span>
              <div className="text-3xl font-bold text-white">{diagnosis.critical_issues}</div>
              <span className="text-[10px] text-zinc-400">Physical & range violations</span>
            </div>

            <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4">
              <span className="text-[10px] uppercase tracking-wider text-zinc-400 block mb-1">
                Warnings
              </span>
              <div className="text-3xl font-bold text-white">{diagnosis.warnings}</div>
              <span className="text-[10px] text-zinc-400">Statistical bounds deviation</span>
            </div>
          </div>

          {/* Action Bar for 1-Click Repair */}
          {diagnosis.issues_count > 0 && !repairResult && (
            <div className="bg-zinc-950 border border-zinc-700 rounded-lg p-5 flex flex-col md:flex-row items-center justify-between gap-4 font-mono">
              <div>
                <h4 className="text-xs font-semibold text-white uppercase flex items-center gap-2">
                  <Sparkles className="w-3.5 h-3.5 text-white" />
                  Self-Healing Repairs Available
                </h4>
                <p className="text-xs text-zinc-400 mt-1">
                  The Quality Doctor can automatically impute missing fields, clamp statistical outliers to IQR fences, and enforce non-negativity invariants.
                </p>
              </div>

              <button
                onClick={handleApplyRepair}
                disabled={loading}
                className="flex items-center gap-2 bg-white hover:bg-zinc-200 text-black font-semibold px-4 py-2 rounded text-xs transition-colors shadow-sm whitespace-nowrap"
              >
                <Wrench className="w-3.5 h-3.5" />
                Apply 1-Click Automated Self-Healing Repair
              </button>
            </div>
          )}

          {/* Repair Result Banner */}
          {repairResult && (
            <div className="bg-zinc-950 border border-white rounded-lg p-5 font-mono">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2 text-white font-semibold text-xs uppercase">
                  <CheckCircle2 className="w-4 h-4 text-white" />
                  Self-Healing Repairs Successfully Applied
                </div>
                <span className="text-xs font-bold text-black bg-white px-2.5 py-0.5 rounded">
                  +{repairResult.health_gain}% Health Gain (Now {repairResult.final_health_score}%)
                </span>
              </div>
              <div className="space-y-1.5 mt-2">
                {repairResult.repairs_applied.map((r: any, idx: number) => (
                  <div key={idx} className="text-xs text-zinc-300 flex items-center gap-2 font-mono">
                    <span className="text-white font-bold">• [{r.action}]</span>
                    <span>{r.details}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Issue List */}
          <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5 font-mono">
            <h3 className="text-xs font-semibold text-white mb-4 uppercase tracking-wider">Diagnostic Findings</h3>

            {diagnosis.issues.length === 0 ? (
              <div className="text-center py-8 text-white text-xs flex flex-col items-center gap-2">
                <CheckCircle2 className="w-6 h-6 text-white" />
                No anomalies detected. This dataset is in pristine health.
              </div>
            ) : (
              <div className="space-y-3">
                {diagnosis.issues.map((issue: any) => (
                  <div
                    key={issue.id}
                    className="p-4 rounded bg-black border border-zinc-800 flex flex-col md:flex-row md:items-center justify-between gap-3 font-mono"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span
                          className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${
                            issue.severity === "critical"
                              ? "bg-white text-black font-semibold"
                              : "bg-zinc-900 text-zinc-300 border border-zinc-700"
                          }`}
                        >
                          {issue.severity}
                        </span>
                        <span className="font-semibold text-white text-xs">{issue.test_name}</span>
                        <span className="text-xs text-zinc-400">({issue.column})</span>
                      </div>
                      <p className="text-xs text-zinc-400">{issue.description}</p>
                      <div className="flex items-center gap-4 text-[11px] text-zinc-400 mt-1">
                        <span>Actual: <code className="text-white">{issue.actual_value}</code></span>
                        <span>Expected: <code className="text-white font-bold">{issue.expected_value}</code></span>
                      </div>
                    </div>

                    <div className="text-right">
                      <span className="text-[11px] text-zinc-300 bg-zinc-900 border border-zinc-700 px-2.5 py-1 rounded">
                        Repair: {issue.suggested_repair}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-12 text-center text-zinc-400 text-xs font-mono">
          Click "Run Health Inspection" above to trigger deep structural, statistical, and domain verification.
        </div>
      )}
    </div>
  );
}
