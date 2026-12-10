"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";

export default function TimelinePage() {
  const { data: subjects = [] } = useQuery({
    queryKey: ["subjects"],
    queryFn: () => api.listSubjects(),
  });

  const [subject, setSubject] = useState<string>("");

  useEffect(() => {
    if (!subject && subjects.length > 0) {
      setSubject(subjects[0].subject);
    }
  }, [subjects, subject]);

  const { data: history = [], isLoading } = useQuery({
    queryKey: ["history", subject],
    queryFn: () => api.getHistory(subject),
    enabled: !!subject,
  });

  const times = history.flatMap((m) => [
    m.valid_from ? new Date(m.valid_from).getTime() : Date.now(),
    m.valid_to
      ? new Date(m.valid_to).getTime()
      : m.expires_at
      ? new Date(m.expires_at).getTime()
      : Date.now(),
  ]);
  const minT = times.length ? Math.min(...times) : Date.now() - 86400000;
  const maxT = times.length ? Math.max(...times, minT + 86400000) : Date.now();
  const span = Math.max(maxT - minT, 1);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-zinc-900">Timeline</h1>
          <p className="text-xs text-zinc-500">
            How facts changed over time per subject
          </p>
        </div>
        <select
          value={subject}
          onChange={(e) => setSubject(e.target.value)}
          className="px-3 py-1.5 text-sm bg-white border border-zinc-200 rounded-lg"
        >
          {subjects.length === 0 && <option value="">No subjects</option>}
          {subjects.map((s) => (
            <option key={s.subject} value={s.subject}>
              Subject: {s.subject}
            </option>
          ))}
        </select>
      </div>

      <div className="bg-white border border-zinc-200 rounded-xl shadow-sm p-6">
        {isLoading ? (
          <p className="text-sm text-zinc-400">Loading timeline...</p>
        ) : history.length === 0 ? (
          <p className="text-sm text-zinc-400">
            No history for this subject yet.
          </p>
        ) : (
          <div className="space-y-4">
            {history.map((m) => {
              const start = m.valid_from
                ? new Date(m.valid_from).getTime()
                : minT;
              const end = m.valid_to
                ? new Date(m.valid_to).getTime()
                : m.expires_at
                ? new Date(m.expires_at).getTime()
                : maxT;
              const leftPct = Math.max(0, ((start - minT) / span) * 100);
              const widthPct = Math.max(6, ((end - start) / span) * 100);
              const isArchived = m.status === "archived";
              const isTemp = !!m.expires_at && !m.valid_to;

              return (
                <div key={m.id} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-zinc-800">{m.text}</span>
                    <span className="font-mono text-zinc-400">
                      {m.valid_from?.slice(0, 10) || "—"} →{" "}
                      {m.valid_to?.slice(0, 10) ||
                        (m.expires_at ? `exp ${m.expires_at.slice(0, 10)}` : "now")}
                    </span>
                  </div>
                  <div className="w-full h-6 bg-zinc-100 rounded-md relative overflow-hidden">
                    <div
                      style={{
                        left: `${leftPct}%`,
                        width: `${Math.min(100 - leftPct, widthPct)}%`,
                      }}
                      className={`absolute top-1 bottom-1 rounded ${
                        isArchived
                          ? "bg-zinc-400"
                          : isTemp
                          ? "bg-emerald-500 border-2 border-dashed border-emerald-800"
                          : "bg-emerald-500"
                      }`}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
