"use client";

import React, { useState } from "react";
import {
  Table as TableIcon,
  Search,
  Filter,
  Download,
  ShieldCheck,
  BarChart2,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { getExportUrl } from "@/lib/api";

interface DataExplorerViewProps {
  dataset: any;
  onNavigateToValidation: () => void;
}

export default function DataExplorerView({ dataset, onNavigateToValidation }: DataExplorerViewProps) {
  const [searchTerm, setSearchTerm] = useState("");
  const [page, setPage] = useState(1);
  const pageSize = 15;

  if (!dataset) {
    return (
      <div className="text-center py-24 max-w-xl mx-auto space-y-3 font-mono">
        <TableIcon className="w-10 h-10 text-zinc-600 mx-auto" />
        <h2 className="text-sm font-bold text-white uppercase tracking-wider">No Dataset Loaded in Explorer</h2>
        <p className="text-xs text-zinc-400">
          Generate a dataset from the <strong>Generate Studio</strong> or open a previously saved dataset from the <strong>Dataset Library</strong>.
        </p>
      </div>
    );
  }

  const records: any[] = dataset.records || [];
  const columns = records.length > 0 ? Object.keys(records[0]) : [];

  // Filter records
  const filtered = records.filter((row) => {
    if (!searchTerm) return true;
    return Object.values(row).some((val) =>
      String(val).toLowerCase().includes(searchTerm.toLowerCase())
    );
  });

  const totalPages = Math.ceil(filtered.length / pageSize) || 1;
  const pageSlice = filtered.slice((page - 1) * pageSize, page * pageSize);

  // Compute column statistics for numerical columns
  const numericSummaries: Record<string, { min: number; max: number; avg: number }> = {};
  columns.forEach((col) => {
    const vals = records
      .map((r) => r[col])
      .filter((v) => typeof v === "number" && !isNaN(v));
    if (vals.length > 0) {
      const min = Math.min(...vals);
      const max = Math.max(...vals);
      const avg = vals.reduce((a, b) => a + b, 0) / vals.length;
      numericSummaries[col] = {
        min: Math.round(min * 100) / 100,
        max: Math.round(max * 100) / 100,
        avg: Math.round(avg * 100) / 100,
      };
    }
  });

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-zinc-800">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3 font-mono">
            <span>DATA EXPLORER</span>
            <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-zinc-900 text-zinc-300 border border-zinc-700">
              INTERACTIVE CORPUS
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1 font-mono">
            Corpus: <strong className="text-white">{dataset.dataset_name || dataset.name}</strong> ({dataset.record_count || records.length} records × {columns.length} features)
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {dataset.dataset_id && (
            <div className="flex items-center gap-2">
              <a
                href={getExportUrl(dataset.dataset_id, "parquet")}
                download
                className="px-3 py-1.5 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-white text-xs font-mono flex items-center gap-1.5 transition"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Parquet</span>
              </a>
              <a
                href={getExportUrl(dataset.dataset_id, "csv")}
                download
                className="px-3 py-1.5 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-white text-xs font-mono flex items-center gap-1.5 transition"
              >
                <Download className="w-3.5 h-3.5" />
                <span>CSV</span>
              </a>
            </div>
          )}
          <button
            onClick={onNavigateToValidation}
            className="px-3.5 py-1.5 rounded bg-white hover:bg-zinc-200 text-black text-xs font-semibold flex items-center gap-1.5 transition shadow-sm font-mono"
          >
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Validation Center</span>
          </button>
        </div>
      </div>

      {/* Feature Summaries Carousel */}
      {Object.keys(numericSummaries).length > 0 && (
        <div className="space-y-2">
          <span className="text-[10px] font-mono uppercase tracking-wider text-zinc-400">
            Continuous Feature Distributions
          </span>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {Object.entries(numericSummaries).slice(0, 6).map(([col, stat]) => (
              <div key={col} className="bg-zinc-950 border border-zinc-800 rounded p-3 text-xs font-mono">
                <span className="text-white truncate block font-bold">{col}</span>
                <div className="mt-2 space-y-0.5 text-zinc-400 text-[11px]">
                  <div>Avg: <span className="text-white font-medium">{stat.avg}</span></div>
                  <div>Min: <span className="text-zinc-300">{stat.min}</span></div>
                  <div>Max: <span className="text-zinc-300">{stat.max}</span></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Table Controls */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-zinc-950 border border-zinc-800 rounded-lg p-3 font-mono">
        <div className="relative w-full sm:w-72">
          <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-zinc-500" />
          <input
            type="text"
            placeholder="Search all records..."
            value={searchTerm}
            onChange={(e) => {
              setSearchTerm(e.target.value);
              setPage(1);
            }}
            className="w-full bg-black border border-zinc-800 rounded pl-9 pr-3 py-1.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-white"
          />
        </div>

        <div className="flex items-center gap-3 text-xs text-zinc-400 font-mono">
          <span>
            {(page - 1) * pageSize + 1}–{Math.min(page * pageSize, filtered.length)} of {filtered.length}
          </span>
          <div className="flex items-center gap-1">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="p-1.5 rounded bg-zinc-900 border border-zinc-800 disabled:opacity-30 hover:bg-zinc-800 text-white"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>
            <span className="px-2 text-white font-medium">{page} / {totalPages}</span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="p-1.5 rounded bg-zinc-900 border border-zinc-800 disabled:opacity-30 hover:bg-zinc-800 text-white"
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Paginated Data Table */}
      <div className="bg-zinc-950 border border-zinc-800 rounded-lg overflow-hidden font-mono">
        <div className="overflow-x-auto max-h-[550px]">
          <table className="w-full text-left text-xs whitespace-nowrap">
            <thead className="sticky top-0 bg-black border-b border-zinc-800 text-zinc-400 z-10 uppercase text-[10px] tracking-wider">
              <tr>
                <th className="p-3 w-12 font-medium text-zinc-500">#</th>
                {columns.map((col) => (
                  <th key={col} className="p-3 font-semibold text-zinc-300">
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-800/80">
              {pageSlice.map((row, ri) => (
                <tr key={ri} className="hover:bg-zinc-900/40 transition">
                  <td className="p-3 text-zinc-500">{(page - 1) * pageSize + ri + 1}</td>
                  {columns.map((col) => {
                    const val = row[col];
                    const isBool = typeof val === "boolean";
                    return (
                      <td key={col} className="p-3 text-zinc-300">
                        {isBool ? (
                          <span className={`px-2 py-0.5 rounded text-[10px] font-semibold font-mono ${val ? "bg-white text-black" : "bg-zinc-900 text-zinc-400 border border-zinc-700"}`}>
                            {val ? "TRUE" : "FALSE"}
                          </span>
                        ) : (
                          String(val ?? "-")
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
