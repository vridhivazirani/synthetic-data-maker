"use client";

import React from "react";
import {
  LayoutDashboard,
  Sparkles,
  Binary,
  Table,
  ShieldCheck,
  Database,
  BotMessageSquare,
  GitCompare,
  Settings,
  ChevronLeft,
  ChevronRight,
  DatabaseZap,
  Network,
  Sliders,
  Stethoscope,
  Cpu,
  FileCheck,
} from "lucide-react";

export type NavSection =
  | "overview"
  | "generate"
  | "relational"
  | "scenarios"
  | "doctor"
  | "ml_lab"
  | "evaluation"
  | "schema"
  | "explorer"
  | "validation"
  | "library"
  | "assistant"
  | "comparison"
  | "settings";

interface SidebarProps {
  currentSection: NavSection;
  onSelectSection: (section: NavSection) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
}

export default function Sidebar({
  currentSection,
  onSelectSection,
  collapsed,
  onToggleCollapse,
}: SidebarProps) {
  const navItems = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "generate", label: "Generate Studio", icon: Sparkles },
    { id: "relational", label: "Relational Architect", icon: Network },
    { id: "scenarios", label: "Scenario Simulator", icon: Sliders },
    { id: "doctor", label: "Quality Doctor", icon: Stethoscope },
    { id: "ml_lab", label: "ML Utility Lab", icon: Cpu },
    { id: "evaluation", label: "Fidelity Lab", icon: FileCheck },
    { id: "schema", label: "Schema Designer", icon: Binary },
    { id: "explorer", label: "Data Explorer", icon: Table },
    { id: "validation", label: "Validation Center", icon: ShieldCheck },
    { id: "library", label: "Dataset Library", icon: Database },
    { id: "assistant", label: "AI Assistant", icon: BotMessageSquare },
    { id: "comparison", label: "Dataset Comparison", icon: GitCompare },
    { id: "settings", label: "Settings & Audit", icon: Settings },
  ];

  return (
    <aside
      className={`h-screen sticky top-0 bg-black border-r border-zinc-800 flex flex-col transition-all duration-300 z-30 select-none ${
        collapsed ? "w-20" : "w-64"
      }`}
    >
      {/* Brand Header */}
      <div className="h-16 flex items-center justify-between px-4 border-b border-zinc-800">
        {!collapsed ? (
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 rounded bg-white text-black flex items-center justify-center font-bold shadow">
              <DatabaseZap className="w-4 h-4 text-black" />
            </div>
            <div>
              <span className="font-bold text-base tracking-widest text-white uppercase">SYNTHIQ</span>
              <span className="block text-[10px] tracking-widest uppercase text-zinc-400 font-medium">
                DATA ENGINE
              </span>
            </div>
          </div>
        ) : (
          <div className="mx-auto w-8 h-8 rounded bg-white text-black flex items-center justify-center font-bold">
            <DatabaseZap className="w-4 h-4 text-black" />
          </div>
        )}

        <button
          onClick={onToggleCollapse}
          className="p-1.5 rounded hover:bg-zinc-900 text-zinc-400 hover:text-white transition"
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      {/* Navigation List */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentSection === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onSelectSection(item.id as NavSection)}
              className={`w-full flex items-center space-x-3 px-3 py-2 rounded text-xs tracking-wide transition-all ${
                isActive
                  ? "bg-white text-black font-semibold shadow-sm"
                  : "text-zinc-400 hover:text-white hover:bg-zinc-900"
              } ${collapsed ? "justify-center px-0" : ""}`}
              title={collapsed ? item.label : undefined}
            >
              <Icon className={`w-4 h-4 flex-shrink-0 ${isActive ? "text-black" : "text-zinc-400"}`} />
              {!collapsed && <span>{item.label}</span>}
            </button>
          );
        })}
      </nav>

      {/* Footer System Status */}
      <div className="p-3 border-t border-zinc-800">
        {!collapsed ? (
          <div className="flex items-center justify-between text-[11px] text-zinc-400 font-mono">
            <div className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-white animate-pulse" />
              <span>CORE v2.0 ACTIVE</span>
            </div>
            <span className="text-[10px] text-zinc-400 border border-zinc-700 px-1 py-0.5 rounded">MONO</span>
          </div>
        ) : (
          <div className="flex justify-center">
            <span className="w-2 h-2 rounded-full bg-white" />
          </div>
        )}
      </div>
    </aside>
  );
}
