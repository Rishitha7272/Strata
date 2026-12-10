"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { api } from "@/lib/api";

export default function EvalPage() {
  const [system, setSystem] = useState("rules");
  const [kind, setKind] = useState("all");
  const [verdict, setVerdict] = useState("all");
  const [openCase, setOpenCase] = useState<number | null>(null);

  const { data: summary } = useQuery({
    queryKey: ["eval-summary"],
    queryFn: () => api.getEvalSummary(),
  });

  const { data: cases = [] } = useQuery({
    queryKey: ["eval-cases", system, kind, verdict],
    queryFn: () => api.getEvalCases({ system, kind, verdict }),
  });

  const mainEntries = Object.entries(summary?.main || {});
  const chartData = mainEntries.map(([name, m]) => ({
    name,
    "QA %": m.qa_acc,
    "Current %": m.current_acc,
    "Temporal %": m.temporal_acc,
  }));

  const ablationEntries = Object.entries(summary?.ablations || {});

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-zinc-900">
          Evaluation Dashboard
        </h1>
        <p className="text-xs text-zinc-500">
          Read-only view of eval/results/* (no LLM calls)
        </p>
      </div>

      {/* Main Results Table + Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 bg-white border border-zinc-200 rounded-xl shadow-sm overflow-hidden">
          <div className="px-4 py-3 border-b border-zinc-200 bg-zinc-50 text-xs font-semibold text-zinc-600 uppercase">
            Main Results
          </div>
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-zinc-100 text-xs text-zinc-500">
                <th className="py-2 px-4">System</th>
                <th className="py-2 px-4">QA %</th>
                <th className="py-2 px-4">Current %</th>
                <th className="py-2 px-4">Temporal %</th>
                <th className="py-2 px-4">Stale Err</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100">
              {mainEntries.map(([name, m]) => (
                <tr key={name}>
                  <td className="py-2.5 px-4 font-semibold">{name}</td>
                  <td className="py-2.5 px-4">{m.qa_acc}%</td>
                  <td className="py-2.5 px-4">{m.current_acc}%</td>
                  <td className="py-2.5 px-4">{m.temporal_acc}%</td>
                  <td className="py-2.5 px-4">{m.stale_err}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="lg:col-span-6 bg-white border border-zinc-200 rounded-xl shadow-sm p-4">
          <div className="text-xs font-semibold text-zinc-600 uppercase mb-3">
            Accuracy Comparison
          </div>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="QA %" fill="#18181b" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Current %" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Temporal %" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Ablations */}
      {ablationEntries.length > 0 && (
        <div className="bg-white border border-zinc-200 rounded-xl shadow-sm overflow-hidden">
          <div className="px-4 py-3 border-b border-zinc-200 bg-zinc-50 text-xs font-semibold text-zinc-600 uppercase">
            Ablations
          </div>
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-zinc-100 text-xs text-zinc-500">
                <th className="py-2 px-4">Variant</th>
                <th className="py-2 px-4">QA %</th>
                <th className="py-2 px-4">Current %</th>
                <th className="py-2 px-4">Temporal %</th>
                <th className="py-2 px-4">Mem Size</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100">
              {ablationEntries.map(([name, m]) => (
                <tr key={name}>
                  <td className="py-2 px-4 font-medium">{name}</td>
                  <td className="py-2 px-4">{m.qa_acc}%</td>
                  <td className="py-2 px-4">{m.current_acc}%</td>
                  <td className="py-2 px-4">{m.temporal_acc}%</td>
                  <td className="py-2 px-4">{m.mem_size}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Case Drill-down */}
      <div className="bg-white border border-zinc-200 rounded-xl shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-zinc-200 bg-zinc-50 flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold text-zinc-600 uppercase">
            Cases ({cases.length})
          </span>
          <div className="flex items-center gap-2">
            <select
              value={system}
              onChange={(e) => setSystem(e.target.value)}
              className="px-2.5 py-1 text-xs bg-white border border-zinc-200 rounded-md"
            >
              <option value="rules">System: rules</option>
              <option value="naive">System: naive</option>
              <option value="llm">System: llm</option>
              <option value="learned">System: learned</option>
            </select>
            <select
              value={kind}
              onChange={(e) => setKind(e.target.value)}
              className="px-2.5 py-1 text-xs bg-white border border-zinc-200 rounded-md"
            >
              <option value="all">Kind: all</option>
              <option value="current">current</option>
              <option value="temporal">temporal</option>
              <option value="expired">expired</option>
              <option value="merged">merged</option>
              <option value="duplicate">duplicate</option>
            </select>
            <select
              value={verdict}
              onChange={(e) => setVerdict(e.target.value)}
              className="px-2.5 py-1 text-xs bg-white border border-zinc-200 rounded-md"
            >
              <option value="all">Verdict: all</option>
              <option value="CORRECT">CORRECT</option>
              <option value="WRONG">WRONG</option>
            </select>
          </div>
        </div>

        <div className="divide-y divide-zinc-100 max-h-[32rem] overflow-y-auto">
          {cases.map((c) => {
            const isOpen = openCase === c.id;
            return (
              <div key={c.id} className="p-3 text-sm">
                <button
                  onClick={() => setOpenCase(isOpen ? null : c.id)}
                  className="w-full flex items-center justify-between text-left gap-3"
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="text-xs font-mono text-zinc-400">
                      #{c.id}
                    </span>
                    <span className="text-xs px-1.5 py-0.5 rounded bg-zinc-100 text-zinc-600">
                      {c.kind}
                    </span>
                    <span className="font-medium text-zinc-800 truncate">
                      {c.question}
                    </span>
                  </div>
                  <span
                    className={`text-xs font-semibold px-2 py-0.5 rounded ${
                      c.verdict === "CORRECT"
                        ? "bg-emerald-50 text-emerald-700"
                        : "bg-red-50 text-red-700"
                    }`}
                  >
                    {c.verdict}
                  </span>
                </button>
                {isOpen && (
                  <div className="mt-3 pl-6 space-y-2 text-xs text-zinc-600 bg-zinc-50 p-3 rounded-lg">
                    <p>
                      <strong>Gold:</strong> {c.gold} | <strong>Answer:</strong>{" "}
                      {c.answer}
                    </p>
                    <p>
                      <strong>Context:</strong> {c.context}
                    </p>
                    {c.actions?.length > 0 && (
                      <div>
                        <strong>Actions:</strong>
                        <ul className="list-disc pl-4 mt-1">
                          {c.actions.map((a, idx) => (
                            <li key={idx}>{a}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
