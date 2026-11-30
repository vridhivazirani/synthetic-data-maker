"use client";

import React, { useEffect, useState } from "react";
import {
  Database,
  Layers,
  ShieldCheck,
  Activity,
  ArrowUpRight,
  Sparkles,
  RefreshCw,
  Clock,
  CheckCircle2,
} from "lucide-react";
import { fetchOverview, OverviewMetrics } from "@/lib/api";

interface OverviewViewProps {
  onQuickGenerate: () => void;
  onOpenDataset: (datasetId: string) => void;
}

export default function OverviewView({ onQuickGenerate, onOpenDataset }: OverviewViewProps) {
  const [metrics, setMetrics] = useState<OverviewMetrics | null>(null);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    try {
      setLoading(true);
      const data = await fetchOverview();
      setMetrics(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-8 h-8 border-2 border-white border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  const m = metrics || {
    total_datasets: 0,
    total_records: 0,
    successful_validations: 0,
    failed_validations: 0,
    overall_health_avg: 100.0,
    domain_distribution: {},
    recent_activity: [],
    generation_history: [],
  };

  return (
    <div className="space-y-8 max-w-7xl mx-auto">
      {/* Top Welcome Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-zinc-800">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3">
            <span>SYNTHIQ OVERVIEW</span>
            <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-zinc-900 text-zinc-300 border border-zinc-700">
              TELEMETRY HUB
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Real-time telemetry, domain distribution, and 6-layer research validation health.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={loadData}
            className="p-2 rounded border border-zinc-800 bg-zinc-950 text-zinc-400 hover:text-white hover:bg-zinc-900 transition"
            title="Refresh metrics"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <button
            onClick={onQuickGenerate}
            className="flex items-center gap-2 px-4 py-2 rounded bg-white hover:bg-zinc-200 text-black text-xs font-semibold shadow-sm transition"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Generate Dataset</span>
          </button>
        </div>
      </div>

      {/* KPI Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
          <div className="flex items-center justify-between text-zinc-400 mb-2">
            <span className="text-[11px] font-mono uppercase tracking-wider">Total Datasets</span>
            <Database className="w-4 h-4 text-zinc-400" />
          </div>
          <div className="text-3xl font-bold text-white font-mono">{m.total_datasets}</div>
          <p className="text-[11px] text-zinc-400 mt-1 font-mono">Active repositories</p>
        </div>

        <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
          <div className="flex items-center justify-between text-zinc-400 mb-2">
            <span className="text-[11px] font-mono uppercase tracking-wider">Records Generated</span>
            <Layers className="w-4 h-4 text-zinc-400" />
          </div>
          <div className="text-3xl font-bold text-white font-mono">{m.total_records.toLocaleString()}</div>
          <p className="text-[11px] text-zinc-400 mt-1 font-mono">Synthesized rows</p>
        </div>

        <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
          <div className="flex items-center justify-between text-zinc-400 mb-2">
            <span className="text-[11px] font-mono uppercase tracking-wider">Pass Rate</span>
            <ShieldCheck className="w-4 h-4 text-white" />
          </div>
          <div className="text-3xl font-bold text-white font-mono">
            {m.total_datasets > 0
              ? `${Math.round((m.successful_validations / Math.max(m.total_datasets, 1)) * 100)}%`
              : "100%"}
          </div>
          <p className="text-[11px] text-zinc-400 mt-1 font-mono">
            {m.successful_validations} passed, {m.failed_validations} flagged
          </p>
        </div>

        <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-5">
          <div className="flex items-center justify-between text-zinc-400 mb-2">
            <span className="text-[11px] font-mono uppercase tracking-wider">Quality Index</span>
            <Activity className="w-4 h-4 text-zinc-400" />
          </div>
          <div className="text-3xl font-bold text-white font-mono">{m.overall_health_avg}%</div>
          <p className="text-[11px] text-zinc-400 mt-1 font-mono">6-Layer composite score</p>
        </div>
      </div>

      {/* Main Content Grid: Domain Distribution & Recent Datasets */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Domain Breakdown */}
        <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-6 lg:col-span-1 flex flex-col justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white mb-1 uppercase tracking-wider font-mono">Domain Distribution</h2>
            <p className="text-xs text-zinc-400 mb-5">Generated dataset volume by discipline</p>

            <div className="space-y-4">
              {Object.keys(m.domain_distribution).length === 0 ? (
                <p className="text-xs text-zinc-400 py-8 text-center font-mono">No datasets generated yet.</p>
              ) : (
                Object.entries(m.domain_distribution).map(([domain, count]) => {
                  const pct = Math.round((count / Math.max(m.total_datasets, 1)) * 100);
                  return (
                    <div key={domain} className="space-y-1.5">
                      <div className="flex justify-between text-xs font-mono">
                        <span className="text-zinc-300 truncate max-w-[180px]">{domain}</span>
                        <span className="text-zinc-400">{count} ({pct}%)</span>
                      </div>
                      <div className="w-full bg-zinc-900 rounded-full h-1.5 overflow-hidden border border-zinc-800">
                        <div
                          className="bg-white h-full rounded-full"
                          style={{ width: `${Math.max(5, pct)}%` }}
                        />
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          <div className="pt-6 border-t border-zinc-800 mt-6 flex items-center justify-between text-xs text-zinc-400 font-mono">
            <span>Universal Domain Support</span>
            <span className="text-white font-semibold">100% DYNAMIC</span>
          </div>
        </div>

        {/* Recent Generation Activity */}
        <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-6 lg:col-span-2">
          <div className="flex items-center justify-between mb-4 pb-2 border-b border-zinc-800">
            <div>
              <h2 className="text-sm font-semibold text-white uppercase tracking-wider font-mono">Recent Datasets</h2>
              <p className="text-xs text-zinc-400">Synthesized data entities ready for download & inspection</p>
            </div>
          </div>

          {m.generation_history.length === 0 ? (
            <div className="text-center py-12 text-zinc-400 text-xs font-mono">
              No recent datasets. Click "Generate Dataset" to start.
            </div>
          ) : (
            <div className="divide-y divide-zinc-800">
              {m.generation_history.slice(0, 5).map((ds) => (
                <div
                  key={ds.id}
                  onClick={() => onOpenDataset(ds.id)}
                  className="py-3.5 flex items-center justify-between hover:bg-zinc-900 px-3 rounded cursor-pointer transition"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-white text-xs">{ds.name}</span>
                      <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-700 text-zinc-300">
                        {ds.domain}
                      </span>
                    </div>
                    <div className="flex items-center gap-3 text-[11px] text-zinc-400 font-mono">
                      <span>{((ds as any).records_count || ds.records || 0).toLocaleString()} rows</span>
                      <span>•</span>
                      <span>{(ds as any).columns_count || ds.columns || 0} columns</span>
                      <span>•</span>
                      <span>{ds.created_at ? new Date(ds.created_at).toLocaleDateString() : "Just now"}</span>
                    </div>
                  </div>

                  <div className="flex items-center gap-4">
                    <div className="text-right">
                      <span className="text-xs font-mono font-bold text-white">{(ds as any).health_score || 100}%</span>
                      <span className="block text-[10px] text-zinc-400 font-mono">HEALTH</span>
                    </div>
                    <ArrowUpRight className="w-4 h-4 text-zinc-400 hover:text-white" />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
