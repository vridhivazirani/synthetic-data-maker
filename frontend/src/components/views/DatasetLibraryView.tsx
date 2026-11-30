"use client";

import React, { useEffect, useState } from "react";
import {
  Database,
  Download,
  Trash2,
  Table,
  ShieldCheck,
  Search,
  RefreshCw,
  FileText,
  ExternalLink,
} from "lucide-react";
import { listDatasets, deleteDataset, getExportUrl } from "@/lib/api";

interface DatasetLibraryViewProps {
  onOpenDataset: (datasetId: string) => void;
  onOpenValidation: (datasetId: string) => void;
}

export default function DatasetLibraryView({
  onOpenDataset,
  onOpenValidation,
}: DatasetLibraryViewProps) {
  const [datasets, setDatasets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState("");

  const loadData = async () => {
    try {
      setLoading(true);
      const res = await listDatasets();
      setDatasets(res.items || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleDelete = async (id: string, name: string) => {
    if (!confirm(`Are you sure you want to delete dataset "${name}"?`)) return;
    try {
      await deleteDataset(id);
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const filtered = datasets.filter(
    (d) =>
      d.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      d.domain.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-zinc-800">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3 font-mono">
            <span>DATASET LIBRARY</span>
            <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-zinc-900 text-zinc-300 border border-zinc-700">
              PERSISTENT REPOSITORY
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1 font-mono">
            Access, inspect, compare, and export previously generated synthetic datasets.
          </p>
        </div>

        <button
          onClick={loadData}
          className="p-2 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-300 transition"
          title="Refresh library"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-zinc-950 border border-zinc-800 rounded-lg p-3 font-mono">
        <div className="relative w-full sm:w-80">
          <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-zinc-500" />
          <input
            type="text"
            placeholder="Search by name or domain..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-black border border-zinc-800 rounded pl-9 pr-3 py-1.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-white"
          />
        </div>

        <div className="text-xs text-zinc-400 font-mono">
          Total Stored: <strong className="text-white">{filtered.length}</strong> datasets
        </div>
      </div>

      {/* Datasets Table */}
      <div className="bg-zinc-950 border border-zinc-800 rounded-lg overflow-hidden font-mono">
        {loading ? (
          <div className="flex justify-center items-center py-20">
            <div className="w-6 h-6 border-2 border-white border-t-transparent rounded-full animate-spin" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-16 text-zinc-400 text-xs font-mono">
            <Database className="w-8 h-8 text-zinc-600 mx-auto mb-2" />
            <span>No datasets found matching your criteria.</span>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs whitespace-nowrap">
              <thead className="bg-black border-b border-zinc-800 text-zinc-400 uppercase text-[10px] tracking-wider">
                <tr>
                  <th className="p-3.5 font-medium">Dataset Name</th>
                  <th className="p-3.5 font-medium">Domain</th>
                  <th className="p-3.5 font-medium">Records</th>
                  <th className="p-3.5 font-medium">Features</th>
                  <th className="p-3.5 font-medium">Mode</th>
                  <th className="p-3.5 font-medium">Quality Score</th>
                  <th className="p-3.5 font-medium">Created</th>
                  <th className="p-3.5 text-right font-medium">Downloads & Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800">
                {filtered.map((d) => (
                  <tr key={d.id} className="hover:bg-zinc-900/40 transition">
                    <td className="p-3.5 font-semibold text-white">{d.name}</td>
                    <td className="p-3.5 text-zinc-300">{d.domain}</td>
                    <td className="p-3.5 text-zinc-200">{d.record_count.toLocaleString()}</td>
                    <td className="p-3.5 text-zinc-400">{d.column_count}</td>
                    <td className="p-3.5">
                      <span className="text-[10px] uppercase font-semibold px-2 py-0.5 rounded bg-black border border-zinc-800 text-zinc-300">
                        {d.generation_mode}
                      </span>
                    </td>
                    <td className="p-3.5">
                      <span className="font-bold text-white font-mono">
                        {d.health_score ? `${d.health_score}%` : "100%"}
                      </span>
                    </td>
                    <td className="p-3.5 text-zinc-400 text-[11px]">
                      {d.created_at ? new Date(d.created_at).toLocaleDateString() : "-"}
                    </td>
                    <td className="p-3.5 text-right">
                      <div className="flex items-center justify-end gap-2">
                        <button
                          onClick={() => onOpenDataset(d.id)}
                          className="px-2.5 py-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-white text-[11px] flex items-center gap-1 transition"
                          title="Open in Explorer"
                        >
                          <Table className="w-3 h-3" />
                          <span>Explore</span>
                        </button>

                        <button
                          onClick={() => onOpenValidation(d.id)}
                          className="px-2.5 py-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-white text-[11px] flex items-center gap-1 transition"
                          title="View 6-Layer Report"
                        >
                          <ShieldCheck className="w-3 h-3" />
                          <span>Report</span>
                        </button>

                        <a
                          href={getExportUrl(d.id, "parquet")}
                          download
                          className="p-1.5 rounded hover:bg-zinc-900 text-zinc-400 hover:text-white transition"
                          title="Download Parquet"
                        >
                          <Download className="w-3.5 h-3.5" />
                        </a>

                        <button
                          onClick={() => handleDelete(d.id, d.name)}
                          className="p-1.5 rounded hover:bg-zinc-900 text-zinc-500 hover:text-white transition"
                          title="Delete Dataset"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
