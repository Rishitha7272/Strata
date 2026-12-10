import type { ActionType } from "@/lib/types";

const STYLES: Record<ActionType | string, string> = {
  RETAIN: "bg-emerald-100 text-emerald-800 border-emerald-300",
  UPDATE: "bg-blue-100 text-blue-800 border-blue-300",
  ARCHIVE: "bg-amber-100 text-amber-800 border-amber-300",
  NOOP: "bg-zinc-100 text-zinc-700 border-zinc-300",
  CONSOLIDATE: "bg-purple-100 text-purple-800 border-purple-300",
  FORGET: "bg-red-100 text-red-800 border-red-300",
};

export function ActionBadge({ action }: { action: string }) {
  const cls = STYLES[action] || "bg-zinc-100 text-zinc-700 border-zinc-300";
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold border ${cls}`}
    >
      {action}
    </span>
  );
}
