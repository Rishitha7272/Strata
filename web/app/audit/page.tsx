"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { ActionBadge } from "@/components/ActionBadge";

export default function AuditPage() {
  const [action, setAction] = useState("all");
  const [policy, setPolicy] = useState("all");

  const { data: entries = [], isLoading } = useQuery({
    queryKey: ["audit", action, policy],
    queryFn: () => api.listAudit({ action, policy, limit: 100 }),
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold text-zinc-900">Audit Log</h1>
        <div className="flex items-center gap-2">
          <select
            value={action}
            onChange={(e) => setAction(e.target.value)}
            className="px-3 py-1.5 text-sm bg-white border border-zinc-200 rounded-lg"
          >
            <option value="all">Action: all</option>
            <option value="RETAIN">RETAIN</option>
            <option value="UPDATE">UPDATE</option>
            <option value="ARCHIVE">ARCHIVE</option>
            <option value="NOOP">NOOP</option>
            <option value="CONSOLIDATE">CONSOLIDATE</option>
            <option value="FORGET">FORGET</option>
          </select>
          <select
            value={policy}
            onChange={(e) => setPolicy(e.target.value)}
            className="px-3 py-1.5 text-sm bg-white border border-zinc-200 rounded-lg"
          >
            <option value="all">Policy: all</option>
            <option value="rules">rules</option>
            <option value="llm">llm</option>
            <option value="learned">learned</option>
          </select>
        </div>
      </div>

      <div className="bg-white border border-zinc-200 rounded-xl shadow-sm divide-y divide-zinc-100">
        {isLoading && (
          <p className="p-6 text-sm text-zinc-400 text-center">
            Loading audit log...
          </p>
        )}
        {!isLoading && entries.length === 0 && (
          <p className="p-6 text-sm text-zinc-400 text-center">
            No audit entries yet.
          </p>
        )}
        {entries.map((e, i) => (
          <div key={i} className="p-4 flex flex-col gap-1.5 text-sm">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <ActionBadge action={e.action} />
                <span className="text-xs font-mono text-zinc-500">
                  {e.memory_id}
                </span>
                {e.policy && (
                  <span className="text-xs px-2 py-0.5 rounded bg-zinc-100 text-zinc-600">
                    {e.policy}
                  </span>
                )}
              </div>
              <span className="text-xs font-mono text-zinc-400">
                {e.time?.replace("T", " ").slice(0, 19)}
              </span>
            </div>
            {e.old_text && (
              <p className="text-xs text-zinc-500 line-through">
                {e.old_text}
              </p>
            )}
            {e.new_text && (
              <p className="text-sm text-zinc-800">{e.new_text}</p>
            )}
            {e.reason && <p className="text-xs text-zinc-500">{e.reason}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}
