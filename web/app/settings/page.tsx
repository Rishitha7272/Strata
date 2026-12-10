"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Play, Trash2, Wrench } from "lucide-react";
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

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: () => api.getSettings(),
  });

  const { data: summary } = useQuery({
    queryKey: ["eval-summary"],
    queryFn: () => api.getEvalSummary(),
  });

  const updateMut = useMutation({
    mutationFn: (body: { policy?: string; day_offset?: number }) =>
      api.updateSettings(body),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["settings"] });
      setStatusMsg("Settings updated.");
    },
  });

  const maintainMut = useMutation({
    mutationFn: () => api.runMaintenance(),
    onSuccess: (report) => {
      queryClient.invalidateQueries({ queryKey: ["memories"] });
      setStatusMsg(`Maintenance complete: ${report.length} items processed.`);
    },
  });

  const demoMut = useMutation({
    mutationFn: () => api.loadDemo("chennai"),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["memories"] });
      queryClient.invalidateQueries({ queryKey: ["subjects"] });
      queryClient.invalidateQueries({ queryKey: ["audit"] });
      queryClient.invalidateQueries({ queryKey: ["settings"] });
      setStatusMsg(
        `Loaded "${res.scenario}" demo (${res.actions.length} actions).`
      );
    },
  });

  const resetMut = useMutation({
    mutationFn: () => api.resetStore(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["memories"] });
      queryClient.invalidateQueries({ queryKey: ["subjects"] });
      queryClient.invalidateQueries({ queryKey: ["audit"] });
      queryClient.invalidateQueries({ queryKey: ["settings"] });
      setStatusMsg("Store reset.");
    },
  });

  const mainEntries = Object.entries(summary?.main || {});
  const chartData = mainEntries.map(([name, m]) => ({
    name,
    "QA %": m.qa_acc,
    "Current %": m.current_acc,
    "Temporal %": m.temporal_acc,
  }));

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold text-zinc-900">Settings</h1>

      {statusMsg && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">
          {statusMsg}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white border border-zinc-200 rounded-xl shadow-sm p-5 space-y-4">
          <div>
            <label className="block text-sm font-medium text-zinc-800 mb-1">
              Memory Policy
            </label>
            <select
              value={settings?.policy || "rules"}
              onChange={(e) => updateMut.mutate({ policy: e.target.value })}
              className="w-full px-3 py-2 text-sm bg-white border border-zinc-200 rounded-lg"
            >
              <option value="rules">rules (deterministic)</option>
              <option value="llm">llm (LLM-based)</option>
              <option value="learned">learned (classifier)</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-zinc-800 mb-1">
              Time Offset (days)
            </label>
            <input
              type="number"
              value={settings?.day_offset ?? 0}
              onChange={(e) =>
                updateMut.mutate({ day_offset: Number(e.target.value) })
              }
              className="w-32 px-3 py-2 text-sm border border-zinc-200 rounded-lg"
            />
          </div>
        </div>

        <div className="bg-white border border-zinc-200 rounded-xl shadow-sm p-5 space-y-3">
          <h2 className="text-sm font-semibold text-zinc-800">Actions</h2>
          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => demoMut.mutate()}
              disabled={demoMut.isPending}
              className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-zinc-900 text-white text-sm font-medium hover:bg-zinc-800 disabled:opacity-50 cursor-pointer"
            >
              <Play className="w-4 h-4" />
              Load Chennai Demo
            </button>

            <button
              onClick={() => maintainMut.mutate()}
              disabled={maintainMut.isPending}
              className="flex items-center gap-1.5 px-4 py-2 rounded-lg border border-zinc-200 bg-white text-zinc-800 text-sm font-medium hover:bg-zinc-50 disabled:opacity-50 cursor-pointer"
            >
              <Wrench className="w-4 h-4" />
              Run Maintenance
            </button>

            <button
              onClick={() => resetMut.mutate()}
              disabled={resetMut.isPending}
              className="flex items-center gap-1.5 px-4 py-2 rounded-lg border border-red-200 bg-red-50 text-red-700 text-sm font-medium hover:bg-red-100 disabled:opacity-50 cursor-pointer"
            >
              <Trash2 className="w-4 h-4" />
              Reset Store
            </button>
          </div>
        </div>
      </div>

      {/* Main Results & Accuracy Comparison */}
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
    </div>
  );
}
