"use client";

import { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";

export function useRecallEvents() {
  const queryClient = useQueryClient();

  useEffect(() => {
    const es = new EventSource("/api/events");

    es.addEventListener("memory.changed", () => {
      queryClient.invalidateQueries({ queryKey: ["memories"] });
      queryClient.invalidateQueries({ queryKey: ["subjects"] });
      queryClient.invalidateQueries({ queryKey: ["history"] });
      queryClient.invalidateQueries({ queryKey: ["audit"] });
    });

    es.addEventListener("settings.changed", () => {
      queryClient.invalidateQueries({ queryKey: ["settings"] });
    });

    return () => {
      es.close();
    };
  }, [queryClient]);
}
