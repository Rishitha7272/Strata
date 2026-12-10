"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RotateCcw, Search, Trash2, X } from "lucide-react";
import { api } from "@/lib/api";
import type { Memory } from "@/lib/types";
import { ActionBadge } from "@/components/ActionBadge";

export default function MemoriesPage() {
  const queryClient = useQueryClient();
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("all");
  const [subject, setSubject] = useState("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [confirmReset, setConfirmReset] = useState(false);

  const { data: memories = [], isLoading } = useQuery({
    queryKey: ["memories", status, subject, q],
    queryFn: () =>
      api.listMemories({
        status,
        subject,
        q: q || undefined,
      }),
  });

  const { data: subjects = [] } = useQuery({
    queryKey: ["subjects"],
    queryFn: () => api.listSubjects(),
  });

  const { data: detail } = useQuery({
    queryKey: ["memory-detail", selectedId],
    queryFn: () => api.getMemory(selectedId!),
    enabled: !!selectedId,
  });

  const forgetMut = useMutation({
    mutationFn: (id: string) => api.forgetMemory(id),
    onSuccess: () => {
      setSelectedId(null);
      queryClient.invalidateQueries({ queryKey: ["memories"] });
      queryClient.invalidateQueries({ queryKey: ["subjects"] });
      queryClient.invalidateQueries({ queryKey: ["audit"] });
    },
  });

  const resetMut = useMutation({
    mutationFn: () => api.resetStore(),
    onSuccess: () => {
      setSelectedId(null);
      setConfirmReset(false);
      queryClient.invalidateQueries({ queryKey: ["memories"] });
      queryClient.invalidateQueries({ queryKey: ["subjects"] });
      queryClient.invalidateQueries({ queryKey: ["audit"] });
      queryClient.invalidateQueries({ queryKey: ["history"] });
      queryClient.invalidateQueries({ queryKey: ["settings"] });
    },
  });

  const formatRange = (m: Memory) => {
    const from = m.valid_from ? m.valid_from.slice(0, 10) : "—";
    const to = m.valid_to
      ? m.valid_to.slice(0, 10)
      : m.expires_at
      ? `until ${m.expires_at.slice(0, 10)}`
      : "→";
    return `${from} ${to}`;
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold text-zinc-900">Memory Explorer</h1>
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-4 h-4 text-zinc-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search memories..."
              className="pl-9 pr-3 py-1.5 text-sm bg-white border border-zinc-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-zinc-900"
            />
          </div>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="px-3 py-1.5 text-sm bg-white border border-zinc-200 rounded-lg"
          >
            <option value="all">Status: all</option>
            <option value="active">active</option>
            <option value="archived">archived</option>
          </select>
          <select
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            className="px-3 py-1.5 text-sm bg-white border border-zinc-200 rounded-lg"
          >
            <option value="all">Subject: all</option>
            {subjects.map((s) => (
              <option key={s.subject} value={s.subject}>
                {s.subject} ({s.active}/{s.archived})
              </option>
            ))}
          </select>
          <button
            onClick={() => setConfirmReset(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-lg border border-red-200 bg-red-50 text-red-700 hover:bg-red-100 cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Reset
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div
          className={`${
            selectedId ? "lg:col-span-8" : "lg:col-span-12"
          } bg-white border border-zinc-200 rounded-xl shadow-sm overflow-hidden`}
        >
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="border-b border-zinc-200 bg-zinc-50 text-xs text-zinc-500 uppercase">
                <th className="py-2.5 px-4 font-medium">Text</th>
                <th className="py-2.5 px-4 font-medium">Subject</th>
                <th className="py-2.5 px-4 font-medium">Status</th>
                <th className="py-2.5 px-4 font-medium">Valid</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100">
              {isLoading && (
                <tr>
                  <td colSpan={4} className="py-8 text-center text-zinc-400">
                    Loading memories...
                  </td>
                </tr>
              )}
              {!isLoading && memories.length === 0 && (
                <tr>
                  <td colSpan={4} className="py-8 text-center text-zinc-400">
                    No memories found.
                  </td>
                </tr>
              )}
              {memories.map((m) => (
                <tr
                  key={m.id}
                  onClick={() => setSelectedId(m.id)}
                  className={`cursor-pointer transition-colors hover:bg-zinc-50 ${
                    m.status === "archived" ? "text-zinc-400" : "text-zinc-800"
                  } ${selectedId === m.id ? "bg-zinc-100" : ""}`}
                >
                  <td className="py-2.5 px-4 font-medium">{m.text}</td>
                  <td className="py-2.5 px-4">{m.subject}</td>
                  <td className="py-2.5 px-4">
                    <span
                      className={`inline-block px-2 py-0.5 rounded text-xs ${
                        m.status === "active"
                          ? "bg-emerald-50 text-emerald-700"
                          : "bg-zinc-100 text-zinc-500"
                      }`}
                    >
                      {m.status}
                    </span>
                  </td>
                  <td className="py-2.5 px-4 font-mono text-xs">
                    {formatRange(m)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {selectedId && detail && (
          <div className="lg:col-span-4 bg-white border border-zinc-200 rounded-xl shadow-sm p-4 space-y-4 h-fit">
            <div className="flex items-start justify-between gap-2">
              <h2 className="font-semibold text-sm text-zinc-900">
                Detail Drawer
              </h2>
              <button
                onClick={() => setSelectedId(null)}
                className="p-1 rounded hover:bg-zinc-100 text-zinc-400"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-1">
              <p className="text-sm font-medium text-zinc-900">
                {detail.memory.text}
              </p>
              <p className="text-xs text-zinc-500">
                subject: {detail.memory.subject} · conf{" "}
                {detail.memory.confidence?.toFixed(2)} · used{" "}
                {detail.memory.access_count}×
              </p>
            </div>

            <div className="border-t border-zinc-100 pt-3">
              <h3 className="text-xs font-semibold text-zinc-500 uppercase mb-2">
                Audit trail
              </h3>
              {detail.audit.length === 0 ? (
                <p className="text-xs text-zinc-400">No audit entries.</p>
              ) : (
                <ul className="space-y-2">
                  {detail.audit.map((a, i) => (
                    <li
                      key={i}
                      className="text-xs bg-zinc-50 border border-zinc-100 rounded p-2 space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <ActionBadge action={a.action} />
                        <span className="text-zinc-400 font-mono">
                          {a.time?.slice(0, 10)}
                        </span>
                      </div>
                      {a.reason && <p className="text-zinc-600">{a.reason}</p>}
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="pt-2 flex gap-2">
              <button
                onClick={() => forgetMut.mutate(detail.memory.id)}
                disabled={forgetMut.isPending}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-red-50 text-red-700 border border-red-200 hover:bg-red-100 text-xs font-medium"
              >
                <Trash2 className="w-3.5 h-3.5" />
                Forget
              </button>
            </div>
          </div>
        )}
      </div>

      {confirmReset && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="bg-white border border-zinc-200 rounded-xl shadow-lg max-w-sm w-full p-5 space-y-4">
            <p className="text-sm font-medium text-zinc-900">
              Are you sure you want to clear all the memory?
            </p>
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setConfirmReset(false)}
                disabled={resetMut.isPending}
                className="px-3.5 py-1.5 text-sm rounded-lg border border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-50 cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={() => resetMut.mutate()}
                disabled={resetMut.isPending}
                className="px-3.5 py-1.5 text-sm font-medium rounded-lg bg-red-600 text-white hover:bg-red-700 disabled:opacity-50 cursor-pointer"
              >
                {resetMut.isPending ? "Clearing..." : "Yes"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
