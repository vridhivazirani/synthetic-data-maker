"use client";

import React, { useState } from "react";
import {
  BotMessageSquare,
  Send,
  Sparkles,
  CheckCircle2,
  Sliders,
  FileCode,
} from "lucide-react";
import { askAssistant, UniversalSchema } from "@/lib/api";

interface AssistantViewProps {
  activeDatasetId?: string;
  activeSchema?: UniversalSchema | null;
  onApplySchemaPatch?: (newSchema: UniversalSchema) => void;
}

interface ChatMessage {
  sender: "user" | "assistant";
  text: string;
  patch?: UniversalSchema;
}

export default function AssistantView({
  activeDatasetId,
  activeSchema,
  onApplySchemaPatch,
}: AssistantViewProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      sender: "assistant",
      text: "Hello. I am your SYNTHIQ Data Assistant grounded on your active dataset. Ask me to explain features, diagnose validation warnings, add columns, or adapt this dataset for downstream classification.",
    },
  ]);
  const [inputMsg, setInputMsg] = useState("");
  const [loading, setLoading] = useState(false);

  const quickPrompts = [
    "Explain this dataset schema",
    "Why did validation flag any warnings?",
    "Add an event timestamp column",
    "Make this dataset suitable for classification",
  ];

  const handleSend = async (text = inputMsg) => {
    if (!text.trim()) return;
    const userMsg: ChatMessage = { sender: "user", text };
    setMessages((prev) => [...prev, userMsg]);
    setInputMsg("");
    setLoading(true);

    try {
      const res = await askAssistant(text, activeDatasetId, activeSchema || undefined);
      const assistantMsg: ChatMessage = {
        sender: "assistant",
        text: res.reply,
        patch: res.modified_schema,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        { sender: "assistant", text: "Error: " + (err.message || "Failed to get response") },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto flex flex-col h-[750px] font-mono">
      {/* Header */}
      <div className="pb-4 border-b border-zinc-800">
        <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3">
          <span>AI DATA ASSISTANT</span>
          <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-zinc-900 text-zinc-300 border border-zinc-700">
            GROUNDED CO-PILOT
          </span>
        </h1>
        <p className="text-xs text-zinc-400 mt-1">
          Contextually grounded on active dataset to guide feature engineering and validation self-correction.
        </p>
      </div>

      {/* Chat Messages Window */}
      <div className="flex-1 bg-zinc-950 border border-zinc-800 rounded-lg p-5 overflow-y-auto space-y-4">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`flex ${m.sender === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[80%] rounded-lg p-4 text-xs leading-relaxed space-y-2.5 ${
                m.sender === "user"
                  ? "bg-white text-black font-medium shadow-sm"
                  : "bg-black border border-zinc-800 text-zinc-200"
              }`}
            >
              <div className="whitespace-pre-line">{m.text}</div>

              {m.patch && onApplySchemaPatch && (
                <div className="pt-2 border-t border-zinc-800 flex items-center justify-between gap-3">
                  <span className="text-[11px] text-zinc-300 font-semibold flex items-center gap-1">
                    <Sparkles className="w-3.5 h-3.5" />
                    <span>Schema patch ready</span>
                  </span>
                  <button
                    onClick={() => onApplySchemaPatch(m.patch!)}
                    className="px-3 py-1 rounded bg-white text-black hover:bg-zinc-200 text-[11px] font-bold transition"
                  >
                    Apply to Active Schema
                  </button>
                </div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex justify-start">
            <div className="bg-black border border-zinc-800 rounded-lg p-3 text-xs text-zinc-400 flex items-center gap-2">
              <div className="w-3 h-3 border-2 border-white border-t-transparent rounded-full animate-spin" />
              <span>Analyzing schema and dataset context...</span>
            </div>
          </div>
        )}
      </div>

      {/* Suggested Chips & Input Box */}
      <div className="space-y-3">
        <div className="flex flex-wrap gap-2">
          {quickPrompts.map((p, i) => (
            <button
              key={i}
              onClick={() => handleSend(p)}
              className="text-[11px] px-3 py-1 rounded bg-zinc-900 border border-zinc-800 text-zinc-300 hover:text-white hover:border-zinc-600 transition"
            >
              {p}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <input
            type="text"
            value={inputMsg}
            onChange={(e) => setInputMsg(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Ask about your schema, feature relationships, or request modifications..."
            className="flex-1 bg-black border border-zinc-800 rounded-lg px-4 py-3 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-white font-mono"
          />
          <button
            onClick={() => handleSend()}
            disabled={loading || !inputMsg.trim()}
            className="p-3 bg-white hover:bg-zinc-200 disabled:opacity-40 text-black rounded-lg transition"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
