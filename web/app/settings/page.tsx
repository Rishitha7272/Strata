"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Play, RefreshCw, Trash2, Wrench } from "lucide-react";
import { api } from "@/lib/api";

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: () => api.getSettings(),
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

  return (
    <div className="max-w-2xl space-y-6">
      <h1 className="text-xl font-semibold text-zinc-900">Settings</h1>

      {statusMsg && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">
          {statusMsg}
        </div>
      )}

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
          <div className="flex gap-2">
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
      </div>

      <div className="bg-white border border-zinc-200 rounded-xl shadow-sm p-5 space-y-3">
        <h2 className="text-sm font-semibold text-zinc-800">Actions</h2>
        <div className="flex flex-wrap gap-3">
          <button
            onClick={() => demoMut.mutate()}
            disabled={demoMut.isPending}
            className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-zinc-900 text-white text-sm font-medium hover:bg-zinc-800 disabled:opacity-50"
          >
            <Play className="w-4 h-4" />
            Load Chennai Demo
          </button>

          <button
            onClick={() => maintainMut.mutate()}
            disabled={maintainMut.isPending}
            className="flex items-center gap-1.5 px-4 py-2 rounded-lg border border-zinc-200 bg-white text-zinc-800 text-sm font-medium hover:bg-zinc-50 disabled:opacity-50"
          >
            <Wrench className="w-4 h-4" />
            Run Maintenance
          </button>

          <button
            onClick={() => resetMut.mutate()}
            disabled={resetMut.isPending}
            className="flex items-center gap-1.5 px-4 py-2 rounded-lg border border-red-200 bg-red-50 text-red-700 text-sm font-medium hover:bg-red-100 disabled:opacity-50"
          >
            <Trash2 className="w-4 h-4" />
            Reset Store
          </button>
        </div>
      </div>
    </div>
  );
}
