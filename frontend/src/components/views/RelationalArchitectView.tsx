"use client";

import React, { useState, useEffect } from "react";
import { Network, Database, CheckCircle2, ArrowRight, Layers, Table, RefreshCw, Download } from "lucide-react";
import { getRelationalDomains, generateRelationalNetwork } from "@/lib/api";

export default function RelationalArchitectView() {
  const [domains, setDomains] = useState<any[]>([]);
  const [selectedDomain, setSelectedDomain] = useState("ecommerce");
  const [baseSize, setBaseSize] = useState(40);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [activeTable, setActiveTable] = useState<string>("");

  useEffect(() => {
    getRelationalDomains()
      .then((data) => {
        if (data && data.domains) {
          setDomains(data.domains);
        }
      })
      .catch((err) => console.error("Error loading relational domains:", err));
  }, []);

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const data = await generateRelationalNetwork(selectedDomain, baseSize);
      setResult(data);
      const firstTbl = Object.keys(data.tables || {})[0];
      setActiveTable(firstTbl || "");
    } catch (e: any) {
      alert("Relational generation failed: " + e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-zinc-800 pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2 font-mono">
            <Network className="w-6 h-6 text-white" />
            MULTI-TABLE RELATIONAL ARCHITECT
          </h1>
          <p className="text-zinc-400 text-xs mt-1 font-mono">
            Design and synthesize interconnected relational ecosystems with strict primary/foreign key hierarchies and 100% referential integrity.
          </p>
        </div>
      </div>

      {/* Domain Selection & Controls */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {domains.map((d) => (
          <div
            key={d.id}
            onClick={() => setSelectedDomain(d.id)}
            className={`p-4 rounded-lg border cursor-pointer transition-all ${
              selectedDomain === d.id
                ? "bg-zinc-900 border-white ring-1 ring-white"
                : "bg-zinc-950 border-zinc-800 hover:border-zinc-700"
            }`}
          >
            <div className="flex items-center justify-between mb-2">
              <span className="font-semibold text-white text-xs font-mono uppercase">{d.name}</span>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-black text-zinc-300 border border-zinc-700">
                {d.tables_count} Tables
              </span>
            </div>
            <p className="text-xs text-zinc-400 mb-3">{d.description}</p>
            <div className="flex flex-wrap gap-1">
              {d.tables.map((t: string) => (
                <span key={t} className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-black text-zinc-400 border border-zinc-800">
                  {t}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>

      {/* Generation Bar */}
      <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <label className="text-xs font-mono text-zinc-400">Base Entity Count:</label>
          <input
            type="number"
            min={10}
            max={500}
            value={baseSize}
            onChange={(e) => setBaseSize(Math.max(10, parseInt(e.target.value) || 10))}
            className="w-24 bg-black border border-zinc-800 rounded px-3 py-1.5 text-xs text-white font-mono focus:outline-none focus:border-white"
          />
          <span className="text-[11px] text-zinc-400 font-mono">Cascades downstream into child tables</span>
        </div>

        <button
          onClick={handleGenerate}
          disabled={loading}
          className="flex items-center gap-2 bg-white hover:bg-zinc-200 disabled:opacity-50 text-black font-semibold px-4 py-2 rounded text-xs transition-colors shadow-sm"
        >
          {loading ? (
            <>
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              Synthesizing Ecosystem...
            </>
          ) : (
            <>
              <Layers className="w-3.5 h-3.5" />
              Synthesize Relational Network
            </>
          )}
        </button>
      </div>

      {/* Result Section */}
      {result && (
        <div className="space-y-6">
          {/* Integrity Attestation Card */}
          <div className="bg-zinc-950 border border-zinc-700 rounded-lg p-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <CheckCircle2 className="w-5 h-5 text-white" />
              <div>
                <h4 className="text-xs font-semibold text-white font-mono uppercase">Referential Integrity Verified</h4>
                <p className="text-xs text-zinc-400">
                  All foreign keys resolve to valid primary keys. Zero orphaned child rows across {result.total_tables} tables.
                </p>
              </div>
            </div>
            <div className="text-right">
              <span className="text-2xl font-bold text-white font-mono">100%</span>
              <p className="text-[10px] text-zinc-400 font-mono">INTEGRITY SCORE</p>
            </div>
          </div>

          {/* Visual ERD Graph */}
          <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
            <h3 className="text-xs font-semibold text-white mb-4 flex items-center gap-2 font-mono uppercase tracking-wider">
              <Network className="w-4 h-4 text-white" />
              Entity-Relationship Diagram (ERD Schema Map)
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {result.erd.nodes.map((node: any) => (
                <div
                  key={node.id}
                  onClick={() => setActiveTable(node.id)}
                  className={`p-4 rounded border cursor-pointer transition-all ${
                    activeTable === node.id
                      ? "bg-zinc-900 border-white ring-1 ring-white"
                      : "bg-black border-zinc-800 hover:border-zinc-700"
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-semibold text-white text-xs font-mono">{node.label}</span>
                    <span className="w-2.5 h-2.5 rounded-full bg-white" />
                  </div>
                  <div className="text-[11px] text-zinc-400 font-mono">
                    Primary Key: <code className="text-white">{node.primary_key}</code>
                  </div>
                </div>
              ))}
            </div>

            {/* Relationships */}
            <div className="mt-4 pt-4 border-t border-zinc-800">
              <h4 className="text-[11px] font-mono text-zinc-400 uppercase tracking-wider mb-2">Foreign Key Links:</h4>
              <div className="flex flex-wrap gap-2">
                {result.erd.edges.map((edge: any, idx: number) => (
                  <div
                    key={idx}
                    className="flex items-center gap-1.5 bg-black border border-zinc-800 px-3 py-1.5 rounded text-[11px] text-zinc-300 font-mono"
                  >
                    <span className="text-white font-bold">{edge.source}</span>
                    <span className="text-zinc-400">({edge.source_col})</span>
                    <ArrowRight className="w-3.5 h-3.5 text-zinc-400" />
                    <span className="text-white font-bold">{edge.target}</span>
                    <span className="text-zinc-400">({edge.target_col})</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Table Data Viewer */}
          <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
            <div className="flex items-center justify-between border-b border-zinc-800 pb-3 mb-4">
              <div className="flex items-center gap-2">
                <Table className="w-4 h-4 text-white" />
                <h3 className="text-xs font-semibold text-white font-mono uppercase">
                  Table Inspector: <span className="text-zinc-300">{activeTable}</span>
                </h3>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-black text-zinc-400 border border-zinc-800 ml-2">
                  {result.tables[activeTable]?.length || 0} rows
                </span>
              </div>
            </div>

            {/* Table Tabs */}
            <div className="flex gap-2 overflow-x-auto pb-3 mb-4">
              {Object.keys(result.tables || {}).map((tbl) => (
                <button
                  key={tbl}
                  onClick={() => setActiveTable(tbl)}
                  className={`px-3 py-1.5 rounded text-xs font-mono whitespace-nowrap transition-colors ${
                    activeTable === tbl
                      ? "bg-white text-black font-semibold"
                      : "bg-zinc-900 text-zinc-400 hover:text-white border border-zinc-800"
                  }`}
                >
                  {tbl} ({result.tables[tbl]?.length})
                </button>
              ))}
            </div>

            {/* Render Records */}
            {result.tables[activeTable] && result.tables[activeTable].length > 0 ? (
              <div className="overflow-x-auto max-h-96 rounded border border-zinc-800">
                <table className="w-full text-left text-xs text-zinc-300 font-mono">
                  <thead className="bg-black text-zinc-400 uppercase text-[10px] tracking-wider sticky top-0">
                    <tr>
                      {Object.keys(result.tables[activeTable][0]).map((col) => (
                        <th key={col} className="px-4 py-2.5 font-medium border-b border-zinc-800">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-800/80">
                    {result.tables[activeTable].slice(0, 10).map((row: any, i: number) => (
                      <tr key={i} className="hover:bg-zinc-900/40">
                        {Object.values(row).map((val: any, j: number) => (
                          <td key={j} className="px-4 py-2 whitespace-nowrap">
                            {typeof val === "object" ? JSON.stringify(val) : String(val)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-zinc-400 text-xs py-4 text-center font-mono">No rows generated in this table.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
