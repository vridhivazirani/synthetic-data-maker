"use client";

import React, { useState, useEffect } from "react";
import { Sliders, Zap, TrendingUp, TrendingDown, ArrowRight, Play, RefreshCw, AlertCircle, Database } from "lucide-react";
import { getScenarioPresets, simulateScenario, listDatasets, getDataset } from "@/lib/api";

interface ScenarioSimulatorProps {
  currentDataset?: any;
}

export default function ScenarioSimulatorView({ currentDataset }: ScenarioSimulatorProps) {
  const [datasets, setDatasets] = useState<any[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState<string>("");
  const [loadedDataset, setLoadedDataset] = useState<any>(currentDataset || null);
  const [presets, setPresets] = useState<any>({});
  const [selectedDomain, setSelectedDomain] = useState("space");
  const [selectedPresetKey, setSelectedPresetKey] = useState("solar_storm");
  const [loading, setLoading] = useState(false);
  const [simulationResult, setSimulationResult] = useState<any>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Custom rules builder
  const [customColumn, setCustomColumn] = useState("");
  const [customOp, setCustomOp] = useState("multiply");
  const [customVal, setCustomVal] = useState(1.5);

  useEffect(() => {
    getScenarioPresets()
      .then((data) => {
        if (data && data.presets) {
          setPresets(data.presets);
        }
      })
      .catch((err) => console.error("Error loading scenario presets:", err));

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
    setSimulationResult(null);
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

  const handleRunPreset = async () => {
    if (!loadedDataset?.records || loadedDataset.records.length === 0) {
      setErrorMsg("Please select or generate a valid dataset first.");
      return;
    }

    const domainPresets = presets[selectedDomain];
    if (!domainPresets || !domainPresets[selectedPresetKey]) return;

    const preset = domainPresets[selectedPresetKey];
    setLoading(true);
    setErrorMsg(null);

    try {
      const res = await simulateScenario({
        records: loadedDataset.records,
        scenario_name: preset.name,
        scenario_description: preset.description,
        rules: preset.rules,
      });
      setSimulationResult(res);
    } catch (e: any) {
      setErrorMsg("Simulation failed: " + e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRunCustom = async () => {
    if (!loadedDataset?.records || loadedDataset.records.length === 0) {
      setErrorMsg("Please select or generate a valid dataset first.");
      return;
    }

    if (!customColumn) {
      setErrorMsg("Please select a target numeric column for custom perturbation.");
      return;
    }

    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await simulateScenario({
        records: loadedDataset.records,
        scenario_name: `Custom Perturbation: ${customColumn} (${customOp} ${customVal})`,
        rules: [{ column: customColumn, operation: customOp, value: customVal }],
      });
      setSimulationResult(res);
    } catch (e: any) {
      setErrorMsg("Custom simulation failed: " + e.message);
    } finally {
      setLoading(false);
    }
  };

  const numericCols = loadedDataset?.records?.[0]
    ? Object.keys(loadedDataset.records[0]).filter((k) => typeof loadedDataset.records[0][k] === "number")
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800 pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2 font-mono">
            <Sliders className="w-6 h-6 text-white" />
            COUNTERFACTUAL SCENARIO SIMULATOR
          </h1>
          <p className="text-zinc-400 text-xs mt-1 font-mono">
            Simulate extreme 'what-if' stress environments, macroeconomic shocks, or physical anomalies on your synthetic dataset.
          </p>
        </div>
      </div>

      {/* Dataset Selection Ribbon */}
      <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 flex flex-wrap items-center justify-between gap-4 font-mono">
        <div className="flex items-center gap-3">
          <Database className="w-4 h-4 text-zinc-400" />
          <span className="text-xs text-zinc-400 uppercase">Target Simulation Corpus:</span>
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
            <span>{numericCols.length} Numeric Features</span>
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
        {/* Controls Column */}
        <div className="lg:col-span-1 space-y-6">
          {/* Presets Card */}
          <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
            <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2 font-mono uppercase tracking-wider">
              <Zap className="w-3.5 h-3.5 text-white" />
              Stress Test Presets
            </h3>

            <div className="space-y-3">
              <div>
                <label className="text-[11px] font-mono text-zinc-400 mb-1 block">Domain Category:</label>
                <select
                  value={selectedDomain}
                  onChange={(e) => {
                    setSelectedDomain(e.target.value);
                    const keys = Object.keys(presets[e.target.value] || {});
                    if (keys.length > 0) setSelectedPresetKey(keys[0]);
                  }}
                  className="w-full bg-black border border-zinc-800 rounded px-3 py-2 text-xs text-white font-mono focus:border-white"
                >
                  {Object.keys(presets).map((dom) => (
                    <option key={dom} value={dom}>
                      {dom.toUpperCase()}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-[11px] font-mono text-zinc-400 mb-1 block">Preset Scenario:</label>
                <select
                  value={selectedPresetKey}
                  onChange={(e) => setSelectedPresetKey(e.target.value)}
                  className="w-full bg-black border border-zinc-800 rounded px-3 py-2 text-xs text-white font-mono focus:border-white"
                >
                  {Object.keys(presets[selectedDomain] || {}).map((key) => (
                    <option key={key} value={key}>
                      {presets[selectedDomain][key].name}
                    </option>
                  ))}
                </select>
              </div>

              {presets[selectedDomain]?.[selectedPresetKey] && (
                <p className="text-[11px] text-zinc-400 bg-black p-3 rounded border border-zinc-800 font-mono">
                  {presets[selectedDomain][selectedPresetKey].description}
                </p>
              )}

              <button
                onClick={handleRunPreset}
                disabled={loading}
                className="w-full mt-2 flex items-center justify-center gap-2 bg-white hover:bg-zinc-200 text-black font-semibold py-2 rounded text-xs transition-colors shadow-sm font-mono"
              >
                {loading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                Simulate Selected Scenario
              </button>
            </div>
          </div>

          {/* Custom Rule Builder */}
          <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
            <h3 className="text-xs font-semibold text-white mb-3 font-mono uppercase tracking-wider">Custom Perturbation</h3>
            <div className="space-y-3">
              <div>
                <label className="text-[11px] font-mono text-zinc-400 mb-1 block">Target Column:</label>
                <select
                  value={customColumn}
                  onChange={(e) => setCustomColumn(e.target.value)}
                  className="w-full bg-black border border-zinc-800 rounded px-3 py-2 text-xs text-white font-mono focus:border-white"
                >
                  <option value="">Select column...</option>
                  {numericCols.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-[11px] font-mono text-zinc-400 mb-1 block">Operation:</label>
                  <select
                    value={customOp}
                    onChange={(e) => setCustomOp(e.target.value)}
                    className="w-full bg-black border border-zinc-800 rounded px-3 py-2 text-xs text-white font-mono focus:border-white"
                  >
                    <option value="multiply">Multiply (×)</option>
                    <option value="add">Add (+)</option>
                    <option value="replace">Set Fixed (=)</option>
                  </select>
                </div>
                <div>
                  <label className="text-[11px] font-mono text-zinc-400 mb-1 block">Value / Factor:</label>
                  <input
                    type="number"
                    step="0.1"
                    value={customVal}
                    onChange={(e) => setCustomVal(parseFloat(e.target.value) || 0)}
                    className="w-full bg-black border border-zinc-800 rounded px-3 py-2 text-xs text-white font-mono focus:border-white"
                  />
                </div>
              </div>

              <button
                onClick={handleRunCustom}
                disabled={loading || !customColumn}
                className="w-full mt-2 flex items-center justify-center gap-2 bg-zinc-900 hover:bg-zinc-800 text-white font-medium py-2 rounded text-xs transition-colors border border-zinc-700 font-mono"
              >
                Apply Custom Rule
              </button>
            </div>
          </div>
        </div>

        {/* Results Column */}
        <div className="lg:col-span-2 space-y-6">
          {simulationResult ? (
            <>
              <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
                <div className="flex items-center justify-between border-b border-zinc-800 pb-3 mb-4">
                  <div>
                    <h3 className="text-sm font-semibold text-white font-mono uppercase">{simulationResult.scenario_name}</h3>
                    <p className="text-xs text-zinc-400 mt-0.5">{simulationResult.scenario_description}</p>
                  </div>
                  <span className="text-[11px] font-mono px-2.5 py-1 rounded bg-black text-white border border-zinc-700">
                    {simulationResult.records_perturbed_count} Evaluated
                  </span>
                </div>

                {/* Delta Analysis Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-5">
                  {Object.entries(simulationResult.delta_analysis || {}).map(([col, stats]: [string, any]) => {
                    const isUp = (stats.percentage_change || 0) >= 0;
                    return (
                      <div key={col} className="bg-black p-4 rounded border border-zinc-800">
                        <div className="flex items-center justify-between mb-2">
                          <span className="text-xs font-mono text-zinc-300">{col}</span>
                          <span className="text-xs font-mono font-semibold px-2 py-0.5 rounded bg-zinc-900 border border-zinc-700 text-white flex items-center gap-1">
                            {isUp ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                            {stats.percentage_change > 0 ? `+${stats.percentage_change}%` : `${stats.percentage_change}%`}
                          </span>
                        </div>
                        <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                          <div>
                            <span className="text-zinc-400 block text-[10px]">Baseline Mean</span>
                            <span className="text-zinc-300">{stats.baseline_mean}</span>
                          </div>
                          <div>
                            <span className="text-zinc-400 block text-[10px]">Scenario Mean</span>
                            <span className="text-white font-bold">{stats.scenario_mean}</span>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Perturbed Records Preview */}
                <h4 className="text-[11px] font-mono uppercase tracking-wider text-zinc-400 mb-2">
                  Perturbed Record Preview (First 5 Rows)
                </h4>
                <div className="overflow-x-auto rounded border border-zinc-800">
                  <table className="w-full text-left text-xs text-zinc-300 font-mono">
                    <thead className="bg-black text-zinc-400 uppercase text-[10px]">
                      <tr>
                        {Object.keys(simulationResult.perturbed_records[0] || {}).slice(0, 7).map((col) => (
                          <th key={col} className="px-3 py-2 font-medium border-b border-zinc-800">
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-zinc-800">
                      {simulationResult.perturbed_records.slice(0, 5).map((row: any, i: number) => (
                        <tr key={i} className="hover:bg-zinc-900/40">
                          {Object.values(row).slice(0, 7).map((v: any, j: number) => (
                            <td key={j} className="px-3 py-2 whitespace-nowrap">
                              {String(v)}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          ) : (
            <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-12 text-center text-zinc-400 text-xs font-mono">
              Select a stress test preset or build a custom rule on the left to inspect counterfactual impact.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
