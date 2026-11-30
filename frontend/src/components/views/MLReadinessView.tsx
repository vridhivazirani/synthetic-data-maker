"use client";

import React, { useState, useEffect } from "react";
import { Cpu, BarChart2, CheckCircle2, RefreshCw, AlertCircle, Target, Database } from "lucide-react";
import { trainMLModel, listDatasets, getDataset } from "@/lib/api";

interface MLReadinessProps {
  currentDataset?: any;
}

export default function MLReadinessView({ currentDataset }: MLReadinessProps) {
  const [datasets, setDatasets] = useState<any[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState<string>("");
  const [loadedDataset, setLoadedDataset] = useState<any>(currentDataset || null);
  const [targetColumn, setTargetColumn] = useState("");
  const [modelName, setModelName] = useState("random_forest");
  const [taskType, setTaskType] = useState("auto");
  const [loading, setLoading] = useState(false);
  const [fetchingDatasets, setFetchingDatasets] = useState(false);
  const [trainResults, setTrainResults] = useState<any>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Load available datasets
  useEffect(() => {
    setFetchingDatasets(true);
    listDatasets()
      .then((res) => {
        const items = res.items || [];
        setDatasets(items);

        if (currentDataset && currentDataset.records && currentDataset.records.length > 0) {
          setLoadedDataset(currentDataset);
          setSelectedDatasetId(currentDataset.dataset_id || currentDataset.id || (items[0]?.id || ""));
          const cols = Object.keys(currentDataset.records[0] || {});
          if (cols.length > 0) {
            setTargetColumn(cols[cols.length - 1]);
          }
        } else if (items.length > 0) {
          const firstId = items[0].id;
          setSelectedDatasetId(firstId);
          getDataset(firstId).then((ds) => {
            setLoadedDataset(ds);
            const cols = ds.records && ds.records.length > 0 ? Object.keys(ds.records[0]) : [];
            if (cols.length > 0) {
              setTargetColumn(cols[cols.length - 1]);
            }
          });
        }
      })
      .catch((err) => console.error("Error fetching datasets:", err))
      .finally(() => setFetchingDatasets(false));
  }, [currentDataset]);

  // Handle switching datasets
  const handleDatasetChange = async (id: string) => {
    setSelectedDatasetId(id);
    setErrorMsg(null);
    setTrainResults(null);
    try {
      setLoading(true);
      const ds = await getDataset(id);
      setLoadedDataset(ds);
      const cols = ds.records && ds.records.length > 0 ? Object.keys(ds.records[0]) : [];
      if (cols.length > 0) {
        setTargetColumn(cols[cols.length - 1]);
      }
    } catch (e: any) {
      setErrorMsg("Failed to load dataset: " + e.message);
    } finally {
      setLoading(false);
    }
  };

  const columns = loadedDataset?.records?.[0] ? Object.keys(loadedDataset.records[0]) : [];

  const handleTrain = async () => {
    if (!loadedDataset?.records || loadedDataset.records.length === 0) {
      setErrorMsg("No dataset records found. Please generate or select a valid dataset.");
      return;
    }

    if (!targetColumn) {
      setErrorMsg("Please select a target prediction column.");
      return;
    }

    setLoading(true);
    setErrorMsg(null);

    try {
      const res = await trainMLModel({
        dataset_id: selectedDatasetId || loadedDataset.id || loadedDataset.dataset_id,
        records: loadedDataset.records,
        target_column: targetColumn,
        model_name: modelName,
        task_type: taskType,
      });
      setTrainResults(res);
    } catch (e: any) {
      setErrorMsg(e.message || "ML Model Training failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* View Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800 pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2 font-mono">
            <Cpu className="w-6 h-6 text-white" />
            MACHINE LEARNING READINESS & UTILITY LAB
          </h1>
          <p className="text-zinc-400 text-xs mt-1 font-mono">
            Automated model training, feature importance scoring, and downstream predictive utility evaluation using Scikit-Learn.
          </p>
        </div>
      </div>

      {/* Dataset Selection Ribbon */}
      <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 flex flex-wrap items-center justify-between gap-4 font-mono">
        <div className="flex items-center gap-3">
          <Database className="w-4 h-4 text-zinc-400" />
          <span className="text-xs text-zinc-400 uppercase">Active Training Corpus:</span>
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
            <span className="text-xs text-zinc-500">
              {fetchingDatasets ? "Loading repositories..." : "No datasets available. Please generate one first."}
            </span>
          )}
        </div>

        {loadedDataset && (
          <div className="flex items-center gap-3 text-xs text-zinc-400 font-mono">
            <span>{loadedDataset.records?.length || loadedDataset.record_count || 0} Records</span>
            <span>•</span>
            <span>{columns.length} Features</span>
          </div>
        )}
      </div>

      {errorMsg && (
        <div className="p-3 bg-zinc-950 border border-zinc-700 text-white rounded text-xs font-mono flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Configuration Form */}
        <div className="lg:col-span-1 bg-zinc-950 border border-zinc-800 rounded-lg p-5 space-y-4">
          <h3 className="text-xs font-semibold text-white flex items-center gap-2 font-mono uppercase tracking-wider">
            <Target className="w-3.5 h-3.5 text-white" />
            Experiment Setup
          </h3>

          <div>
            <label className="text-[11px] font-mono text-zinc-400 mb-1 block">Target Column (Predictand):</label>
            <select
              value={targetColumn}
              onChange={(e) => setTargetColumn(e.target.value)}
              className="w-full bg-black border border-zinc-800 rounded px-3 py-2 text-xs text-white font-mono focus:border-white"
            >
              <option value="">Select target column...</option>
              {columns.map((col) => (
                <option key={col} value={col}>
                  {col}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-[11px] font-mono text-zinc-400 mb-1 block">Model Algorithm:</label>
            <select
              value={modelName}
              onChange={(e) => setModelName(e.target.value)}
              className="w-full bg-black border border-zinc-800 rounded px-3 py-2 text-xs text-white font-mono focus:border-white"
            >
              <option value="random_forest">Random Forest (Ensemble Trees)</option>
              <option value="gradient_boosting">Gradient Boosting (GBDT)</option>
              <option value="logistic_regression">Linear Model (Logistic/Ridge)</option>
            </select>
          </div>

          <div>
            <label className="text-[11px] font-mono text-zinc-400 mb-1 block">Task Paradigm:</label>
            <select
              value={taskType}
              onChange={(e) => setTaskType(e.target.value)}
              className="w-full bg-black border border-zinc-800 rounded px-3 py-2 text-xs text-white font-mono focus:border-white"
            >
              <option value="auto">Auto-Infer (Classification or Regression)</option>
              <option value="classification">Classification (Discrete / Categorical)</option>
              <option value="regression">Regression (Continuous Numeric)</option>
            </select>
          </div>

          <button
            onClick={handleTrain}
            disabled={loading || !targetColumn}
            className="w-full mt-4 flex items-center justify-center gap-2 bg-white hover:bg-zinc-200 disabled:opacity-50 text-black font-semibold py-2 rounded text-xs transition-colors shadow-sm font-mono"
          >
            {loading ? (
              <>
                <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                Fitting Scikit-Learn Model...
              </>
            ) : (
              <>
                <Cpu className="w-3.5 h-3.5" />
                Train & Evaluate Model
              </>
            )}
          </button>
        </div>

        {/* Results Panel */}
        <div className="lg:col-span-2 space-y-6">
          {trainResults ? (
            <>
              {/* Metric Summary Cards */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 font-mono">
                  <span className="text-[10px] text-zinc-400 uppercase tracking-wider block mb-1">Utility Score</span>
                  <div className="text-2xl font-bold text-white">
                    {trainResults.overall_ml_utility_score}%
                  </div>
                  <span className="text-[10px] text-zinc-400 font-mono">Downstream utility</span>
                </div>

                {trainResults.task_type === "classification" ? (
                  <>
                    <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 font-mono">
                      <span className="text-[10px] text-zinc-400 uppercase tracking-wider block mb-1">Accuracy</span>
                      <div className="text-2xl font-bold text-white">
                        {(trainResults.metrics.accuracy * 100).toFixed(1)}%
                      </div>
                      <span className="text-[10px] text-zinc-400">Holdout test set</span>
                    </div>
                    <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 font-mono">
                      <span className="text-[10px] text-zinc-400 uppercase tracking-wider block mb-1">F1-Score</span>
                      <div className="text-2xl font-bold text-white">
                        {trainResults.metrics.f1_score}
                      </div>
                      <span className="text-[10px] text-zinc-400">Weighted mean</span>
                    </div>
                    <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 font-mono">
                      <span className="text-[10px] text-zinc-400 uppercase tracking-wider block mb-1">Precision</span>
                      <div className="text-2xl font-bold text-white">
                        {trainResults.metrics.precision}
                      </div>
                      <span className="text-[10px] text-zinc-400">Weighted precision</span>
                    </div>
                  </>
                ) : (
                  <>
                    <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 font-mono">
                      <span className="text-[10px] text-zinc-400 uppercase tracking-wider block mb-1">R² Score</span>
                      <div className="text-2xl font-bold text-white">
                        {trainResults.metrics.r2_score}
                      </div>
                      <span className="text-[10px] text-zinc-400">Explained variance</span>
                    </div>
                    <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 font-mono">
                      <span className="text-[10px] text-zinc-400 uppercase tracking-wider block mb-1">RMSE</span>
                      <div className="text-2xl font-bold text-white">
                        {trainResults.metrics.rmse}
                      </div>
                      <span className="text-[10px] text-zinc-400">Error magnitude</span>
                    </div>
                    <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 font-mono">
                      <span className="text-[10px] text-zinc-400 uppercase tracking-wider block mb-1">MAE</span>
                      <div className="text-2xl font-bold text-white">
                        {trainResults.metrics.mae}
                      </div>
                      <span className="text-[10px] text-zinc-400">Mean absolute error</span>
                    </div>
                  </>
                )}
              </div>

              {/* Feature Importance Rankings */}
              <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
                <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2 font-mono uppercase tracking-wider">
                  <BarChart2 className="w-3.5 h-3.5 text-white" />
                  Feature Importance Ranking (Gini / MDI)
                </h3>
                <div className="space-y-2.5">
                  {trainResults.feature_importances.map((item: any, idx: number) => {
                    const pct = Math.round(item.importance * 100);
                    return (
                      <div key={idx} className="space-y-1">
                        <div className="flex justify-between text-xs font-mono">
                          <span className="text-zinc-300">{item.feature}</span>
                          <span className="text-white font-bold">{item.importance}</span>
                        </div>
                        <div className="w-full bg-black rounded-full h-1.5 overflow-hidden border border-zinc-800">
                          <div
                            className="bg-white h-full rounded-full transition-all duration-500"
                            style={{ width: `${Math.max(5, pct)}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Confusion Matrix (if classification) */}
              {trainResults.task_type === "classification" && trainResults.metrics.confusion_matrix && (
                <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
                  <h3 className="text-xs font-semibold text-white mb-3 font-mono uppercase tracking-wider">Confusion Matrix</h3>
                  <div className="overflow-x-auto">
                    <table className="text-xs text-center font-mono">
                      <tbody>
                        {trainResults.metrics.confusion_matrix.map((row: number[], i: number) => (
                          <tr key={i}>
                            <td className="px-3 py-2 text-zinc-400 text-[11px]">
                              True: {trainResults.metrics.classes?.[i] || `Class ${i}`}
                            </td>
                            {row.map((val: number, j: number) => (
                              <td
                                key={j}
                                className={`px-4 py-2 border border-zinc-800 ${
                                  i === j
                                    ? "bg-zinc-900 text-white font-bold"
                                    : "bg-black text-zinc-500"
                                }`}
                              >
                                {val}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-12 text-center text-zinc-400 text-xs font-mono">
              Select target prediction column and click "Train & Evaluate Model" to assess synthetic data ML readiness.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
