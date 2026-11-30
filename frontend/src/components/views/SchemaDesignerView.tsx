"use client";

import React, { useState } from "react";
import {
  Binary,
  Plus,
  Trash2,
  Play,
  Sliders,
  CheckCircle2,
  Atom,
} from "lucide-react";
import { UniversalSchema, ColumnSpec, generateDataset } from "@/lib/api";

interface SchemaDesignerViewProps {
  schema: UniversalSchema | null;
  onDatasetGenerated: (result: any) => void;
}

export default function SchemaDesignerView({ schema, onDatasetGenerated }: SchemaDesignerViewProps) {
  const [currentSchema, setCurrentSchema] = useState<UniversalSchema | null>(schema);
  const [isGenerating, setIsGenerating] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!currentSchema) {
    return (
      <div className="text-center py-24 max-w-xl mx-auto space-y-3 font-mono">
        <Binary className="w-10 h-10 text-zinc-600 mx-auto" />
        <h2 className="text-sm font-bold text-white uppercase tracking-wider">No Active Schema</h2>
        <p className="text-xs text-zinc-400">
          Go to the <strong>Generate Studio</strong> first and enter a domain prompt to initialize a dynamically engineered schema.
        </p>
      </div>
    );
  }

  const handleUpdateColumn = (index: number, field: keyof ColumnSpec, val: any) => {
    const updated = { ...currentSchema };
    (updated.columns[index] as any)[field] = val;
    setCurrentSchema(updated);
  };

  const handleAddColumn = () => {
    const updated = { ...currentSchema };
    const newCol: ColumnSpec = {
      name: `new_metric_${updated.columns.length + 1}`,
      data_type: "float",
      description: "Custom continuous metric",
      distribution: "normal",
      is_nullable: false,
      null_ratio: 0.0,
      is_unique: false,
    };
    updated.columns.push(newCol);
    setCurrentSchema(updated);
  };

  const handleDeleteColumn = (index: number) => {
    const updated = { ...currentSchema };
    updated.columns.splice(index, 1);
    setCurrentSchema(updated);
  };

  const handleRunGeneration = async () => {
    try {
      setIsGenerating(true);
      setErrorMsg(null);
      const res = await generateDataset({
        schema_spec: currentSchema,
        target_rows: currentSchema.target_row_count,
        seed: currentSchema.seed || 42,
      });
      onDatasetGenerated(res);
    } catch (err: any) {
      setErrorMsg(err.message || "Generation failed");
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <div className="space-y-8 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-zinc-800">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3 font-mono">
            <span>SCHEMA DESIGNER</span>
            <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-zinc-900 text-zinc-300 border border-zinc-700">
              SPECIFICATION ARCHITECT
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1 font-mono">
            Dataset: <code className="text-white font-bold">{currentSchema.dataset_name}</code> ({currentSchema.domain})
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleAddColumn}
            className="px-3.5 py-2 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-white text-xs font-mono transition flex items-center gap-1.5"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add Column</span>
          </button>
          <button
            onClick={handleRunGeneration}
            disabled={isGenerating}
            className="px-4 py-2 rounded bg-white hover:bg-zinc-200 text-black text-xs font-semibold shadow-sm transition flex items-center gap-1.5 disabled:opacity-50 font-mono"
          >
            {isGenerating ? (
              <div className="w-3.5 h-3.5 border-2 border-black border-t-transparent rounded-full animate-spin" />
            ) : (
              <Play className="w-3.5 h-3.5 fill-current" />
            )}
            <span>Generate with Schema</span>
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 bg-zinc-950 border border-zinc-700 text-white rounded text-xs font-mono">
          {errorMsg}
        </div>
      )}

      {/* Columns Table */}
      <div className="bg-zinc-950 border border-zinc-800 rounded-lg overflow-hidden font-mono">
        <div className="p-4 border-b border-zinc-800 bg-black flex justify-between items-center text-xs">
          <span className="font-semibold text-zinc-300 uppercase text-[11px]">
            Configured Features ({currentSchema.columns.length})
          </span>
          <span className="text-zinc-500 text-[11px]">Target Records: {currentSchema.target_row_count}</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-zinc-800 text-zinc-400 bg-black uppercase text-[10px]">
                <th className="p-3 font-medium">Column Name</th>
                <th className="p-3 font-medium">Data Type</th>
                <th className="p-3 font-medium">Unit</th>
                <th className="p-3 font-medium">Distribution / Logic</th>
                <th className="p-3 font-medium">Description</th>
                <th className="p-3 text-center font-medium">Unique</th>
                <th className="p-3 text-right font-medium">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-800">
              {currentSchema.columns.map((col, idx) => (
                <tr key={idx} className="hover:bg-zinc-900/40 transition">
                  <td className="p-3 font-mono font-medium text-white">
                    <input
                      type="text"
                      value={col.name}
                      onChange={(e) => handleUpdateColumn(idx, "name", e.target.value)}
                      className="bg-transparent border-b border-zinc-700 focus:border-white text-white font-mono text-xs focus:outline-none w-36"
                    />
                  </td>
                  <td className="p-3">
                    <select
                      value={col.data_type}
                      onChange={(e) => handleUpdateColumn(idx, "data_type", e.target.value)}
                      className="bg-black border border-zinc-800 rounded px-2 py-1 text-zinc-200 text-xs focus:outline-none"
                    >
                      <option value="string">string</option>
                      <option value="integer">integer</option>
                      <option value="float">float</option>
                      <option value="boolean">boolean</option>
                      <option value="date">date</option>
                      <option value="datetime">datetime</option>
                      <option value="categorical">categorical</option>
                      <option value="uuid">uuid</option>
                    </select>
                  </td>
                  <td className="p-3 text-zinc-400">
                    <input
                      type="text"
                      value={col.unit || ""}
                      onChange={(e) => handleUpdateColumn(idx, "unit", e.target.value || null)}
                      placeholder="-"
                      className="bg-transparent border-b border-zinc-700 text-zinc-300 text-xs w-16 focus:outline-none"
                    />
                  </td>
                  <td className="p-3">
                    {col.formula ? (
                      <span className="text-[11px] font-mono text-white bg-black px-2 py-0.5 rounded border border-zinc-700">
                        {col.formula}
                      </span>
                    ) : (
                      <select
                        value={col.distribution}
                        onChange={(e) => handleUpdateColumn(idx, "distribution", e.target.value)}
                        className="bg-black border border-zinc-800 rounded px-2 py-1 text-zinc-300 text-xs focus:outline-none"
                      >
                        <option value="uniform">uniform</option>
                        <option value="normal">normal</option>
                        <option value="lognormal">lognormal</option>
                        <option value="exponential">exponential</option>
                        <option value="beta">beta</option>
                        <option value="categorical">categorical</option>
                        <option value="deterministic">deterministic</option>
                      </select>
                    )}
                  </td>
                  <td className="p-3 text-zinc-400">
                    <input
                      type="text"
                      value={col.description || ""}
                      onChange={(e) => handleUpdateColumn(idx, "description", e.target.value)}
                      placeholder="Column description..."
                      className="bg-transparent border-b border-zinc-700 text-zinc-400 text-xs w-48 focus:outline-none"
                    />
                  </td>
                  <td className="p-3 text-center">
                    <input
                      type="checkbox"
                      checked={col.is_unique}
                      onChange={(e) => handleUpdateColumn(idx, "is_unique", e.target.checked)}
                      className="accent-white"
                    />
                  </td>
                  <td className="p-3 text-right">
                    <button
                      onClick={() => handleDeleteColumn(idx)}
                      className="p-1 text-zinc-500 hover:text-white transition"
                      title="Remove column"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Domain Constraints Section */}
      {currentSchema.constraints && currentSchema.constraints.length > 0 && (
        <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5 space-y-3 font-mono">
          <div className="flex items-center gap-2 text-xs font-semibold text-white uppercase tracking-wider">
            <Atom className="w-4 h-4 text-white" />
            <span>Domain-Specific Physical & Mathematical Laws Enforced</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {currentSchema.constraints.map((law, li) => (
              <div key={li} className="p-3.5 rounded bg-black border border-zinc-800 text-xs space-y-1.5">
                <div className="flex justify-between items-center">
                  <span className="font-semibold text-white">{law.name}</span>
                  <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-900 text-zinc-300 border border-zinc-700">
                    {law.physical_law || "Physical Bound"}
                  </span>
                </div>
                <code className="block bg-zinc-950 p-2 rounded text-[11px] text-zinc-200 font-mono border border-zinc-800">
                  {law.formula}
                </code>
                <p className="text-[11px] text-zinc-400">{law.description}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
