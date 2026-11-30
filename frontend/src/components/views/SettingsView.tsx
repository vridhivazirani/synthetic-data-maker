"use client";

import React, { useEffect, useState } from "react";
import {
  Settings as SettingsIcon,
  Save,
  Key,
  Shield,
  FileSpreadsheet,
  Clock,
  CheckCircle2,
} from "lucide-react";
import { fetchSettings, updateSettings } from "@/lib/api";

export default function SettingsView() {
  const [settings, setSettings] = useState<any>({
    engine_mode: "hybrid_local",
    default_export_format: "parquet",
    max_repair_retries: 3,
    default_row_count: 100,
    has_gemini_key: false,
    has_openai_key: false,
    audit_logs: [],
  });
  const [geminiKey, setGeminiKey] = useState("");
  const [openaiKey, setOpenaiKey] = useState("");
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchSettings().then((res) => {
      setSettings(res);
    });
  }, []);

  const handleSave = async () => {
    try {
      setLoading(true);
      const payload: any = {
        engine_mode: settings.engine_mode,
        default_export_format: settings.default_export_format,
        max_repair_retries: settings.max_repair_retries,
        default_row_count: settings.default_row_count,
      };
      if (geminiKey) payload.gemini_api_key = geminiKey;
      if (openaiKey) payload.openai_api_key = openaiKey;

      await updateSettings(payload);
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 3000);
      const fresh = await fetchSettings();
      setSettings(fresh);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto font-mono">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3">
          <span>SETTINGS & AUDIT TRAIL</span>
          <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-zinc-900 text-zinc-300 border border-zinc-700">
            SYSTEM CONTROL
          </span>
        </h1>
        <p className="text-xs text-zinc-400 mt-1">
          Configure universal generation engine parameters, LLM providers, and inspect chronological compliance audit logs.
        </p>
      </div>

      {savedSuccess && (
        <div className="p-3 bg-zinc-950 border border-white text-white rounded text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-white" />
          <span>Platform settings updated successfully.</span>
        </div>
      )}

      {/* Configuration Grid */}
      <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-6 space-y-6">
        <h2 className="text-xs font-semibold text-white uppercase tracking-wider">Engine Execution Parameters</h2>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
          <div>
            <label className="block text-[11px] font-mono text-zinc-400 mb-1">
              Generation Engine Mode
            </label>
            <select
              value={settings.engine_mode}
              onChange={(e) => setSettings({ ...settings, engine_mode: e.target.value })}
              className="w-full bg-black border border-zinc-800 rounded px-3 py-2 text-xs text-white focus:outline-none focus:border-white font-mono"
            >
              <option value="hybrid_local">Hybrid (Local Dynamic Solver + LLM fallback)</option>
              <option value="pure_local">Pure Offline (Deterministic Parametric Only)</option>
              <option value="llm_first">LLM First (External API prioritization)</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-mono text-zinc-400 mb-1">
              Default Export Format
            </label>
            <select
              value={settings.default_export_format}
              onChange={(e) => setSettings({ ...settings, default_export_format: e.target.value })}
              className="w-full bg-black border border-zinc-800 rounded px-3 py-2 text-xs text-white focus:outline-none focus:border-white font-mono"
            >
              <option value="parquet">Apache Parquet (.parquet)</option>
              <option value="csv">Standard CSV (.csv)</option>
              <option value="json">JSON Records (.json)</option>
              <option value="excel">Microsoft Excel (.xlsx)</option>
              <option value="sql">SQL Insert Script (.sql)</option>
            </select>
          </div>
        </div>

        <div className="pt-4 border-t border-zinc-800 flex justify-end">
          <button
            onClick={handleSave}
            disabled={loading}
            className="px-4 py-2 rounded bg-white hover:bg-zinc-200 text-black text-xs font-semibold shadow-sm transition flex items-center gap-1.5 disabled:opacity-50"
          >
            <Save className="w-3.5 h-3.5" />
            <span>Save Configuration</span>
          </button>
        </div>
      </div>

      {/* Audit Logs Trail */}
      <div className="bg-zinc-950 border border-zinc-800 rounded-lg p-6">
        <h2 className="text-xs font-semibold text-white uppercase tracking-wider mb-4">
          Chronological Audit Trail (NIST SP 800-226 Compliance)
        </h2>

        {settings.audit_logs && settings.audit_logs.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs whitespace-nowrap">
              <thead className="bg-black border-b border-zinc-800 text-zinc-400 uppercase text-[10px]">
                <tr>
                  <th className="p-3 font-medium">Timestamp</th>
                  <th className="p-3 font-medium">Action Event</th>
                  <th className="p-3 font-medium">Target Entity / Domain</th>
                  <th className="p-3 font-medium">Status</th>
                  <th className="p-3 font-medium">Audit Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800">
                {settings.audit_logs.map((log: any) => (
                  <tr key={log.id} className="hover:bg-zinc-900/40 font-mono">
                    <td className="p-3 text-zinc-400 text-[11px]">
                      {new Date(log.timestamp).toLocaleTimeString()}
                    </td>
                    <td className="p-3 text-white font-semibold">{log.action}</td>
                    <td className="p-3 text-zinc-300">{log.domain || "-"}</td>
                    <td className="p-3">
                      <span className="px-2 py-0.5 rounded text-[10px] bg-black border border-zinc-800 text-zinc-300 font-bold">
                        {log.status}
                      </span>
                    </td>
                    <td className="p-3 text-zinc-400 text-[11px] truncate max-w-xs">{log.details}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-8 text-zinc-400 text-xs font-mono">
            No audit records logged yet.
          </div>
        )}
      </div>
    </div>
  );
}
