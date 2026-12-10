"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Clock, FastForward, RotateCcw } from "lucide-react";
import { api } from "@/lib/api";

export function TimeTravel() {
  const queryClient = useQueryClient();
  const { data: settings } = useQuery({
    queryKey: ["settings"],
    queryFn: () => api.getSettings(),
  });

  const mut = useMutation({
    mutationFn: (day_offset: number) => api.updateSettings({ day_offset }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["settings"] });
    },
  });

  const offset = settings?.day_offset ?? 0;

  return (
    <div className="flex items-center gap-1.5 bg-zinc-100 border border-zinc-200 rounded-md px-2.5 py-1 text-xs">
      <Clock className="w-3.5 h-3.5 text-zinc-500" />
      <span className="font-medium text-zinc-700">
        Day {offset >= 0 ? `+${offset}` : offset}
      </span>
      <button
        onClick={() => mut.mutate(offset + 7)}
        disabled={mut.isPending}
        title="Advance 7 days"
        className="ml-1 px-1.5 py-0.5 rounded bg-white border border-zinc-200 hover:bg-zinc-50 text-zinc-700 flex items-center gap-0.5"
      >
        +7d <FastForward className="w-3 h-3" />
      </button>
      {offset !== 0 && (
        <button
          onClick={() => mut.mutate(0)}
          disabled={mut.isPending}
          title="Reset to Day 0"
          className="p-0.5 rounded hover:bg-zinc-200 text-zinc-500"
        >
          <RotateCcw className="w-3 h-3" />
        </button>
      )}
    </div>
  );
}
