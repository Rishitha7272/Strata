"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Send, Loader2, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import type { Action, Memory } from "@/lib/types";
import { ActionBadge } from "@/components/ActionBadge";

interface Message {
  role: "user" | "assistant";
  content: string;
}

const SUGGESTIONS = [
  "I live in Chennai and drink coffee every morning.",
  "I moved to Bangalore and quit coffee.",
  "Where did I live before?",
];

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [lastActions, setLastActions] = useState<Action[]>([]);
  const [usedMemories, setUsedMemories] = useState<Memory[]>([]);

  const chatMut = useMutation({
    mutationFn: (text: string) => api.chat(text, messages),
    onSuccess: (data) => {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.reply },
      ]);
      setLastActions(data.actions || []);
      setUsedMemories(data.used_memories || []);
    },
  });

  const handleSend = (text?: string) => {
    const msg = (text ?? input).trim();
    if (!msg || chatMut.isPending) return;
    setMessages((prev) => [...prev, { role: "user", content: msg }]);
    if (!text) setInput("");
    chatMut.mutate(msg);
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 h-[calc(100vh-8rem)]">
      {/* Left: Chat Pane */}
      <div className="lg:col-span-7 flex flex-col bg-white border border-zinc-200 rounded-xl shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-zinc-200 flex items-center justify-between bg-zinc-50/50">
          <h1 className="font-semibold text-sm text-zinc-800">
            Chat Playground
          </h1>
          <span className="text-xs text-zinc-500">
            Live Recall tool-calling loop
          </span>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {messages.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-center px-6">
              <Sparkles className="w-8 h-8 text-zinc-300 mb-3" />
              <p className="text-sm font-medium text-zinc-700 mb-1">
                Tell Recall something about yourself
              </p>
              <p className="text-xs text-zinc-500 mb-4 max-w-sm">
                Watch facts get retained, updated, or archived in real time on
                the right panel.
              </p>
              <div className="flex flex-wrap gap-2 justify-center">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => handleSend(s)}
                    className="text-xs px-3 py-1.5 rounded-full border border-zinc-200 bg-zinc-50 hover:bg-zinc-100 text-zinc-700 transition-colors"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m, i) => (
            <div
              key={i}
              className={`flex ${
                m.role === "user" ? "justify-end" : "justify-start"
              }`}
            >
              <div
                className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm ${
                  m.role === "user"
                    ? "bg-zinc-900 text-white"
                    : "bg-zinc-100 text-zinc-800"
                }`}
              >
                {m.content}
              </div>
            </div>
          ))}

          {chatMut.isPending && (
            <div className="flex justify-start">
              <div className="bg-zinc-100 text-zinc-600 rounded-2xl px-4 py-2.5 text-sm flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin" />
                Thinking & updating memory...
              </div>
            </div>
          )}

          {chatMut.isError && (
            <div className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg p-3">
              Error: {(chatMut.error as Error).message}
            </div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="p-3 border-t border-zinc-200 flex gap-2 bg-white"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Tell Recall something..."
            className="flex-1 px-3.5 py-2 text-sm border border-zinc-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-zinc-900"
          />
          <button
            type="submit"
            disabled={!input.trim() || chatMut.isPending}
            className="px-4 py-2 bg-zinc-900 text-white rounded-lg text-sm font-medium hover:bg-zinc-800 disabled:opacity-50 flex items-center gap-1.5"
          >
            <Send className="w-4 h-4" />
            Send
          </button>
        </form>
      </div>

      {/* Right: Activity Panel */}
      <div className="lg:col-span-5 flex flex-col gap-4 overflow-y-auto">
        <div className="bg-white border border-zinc-200 rounded-xl shadow-sm p-4">
          <h2 className="font-semibold text-sm text-zinc-800 mb-3">
            Memory activity (this message)
          </h2>
          {lastActions.length === 0 ? (
            <p className="text-xs text-zinc-400">
              No memory writes triggered on the last turn.
            </p>
          ) : (
            <ul className="space-y-2.5">
              {lastActions.map((a, idx) => (
                <li
                  key={idx}
                  className="p-2.5 rounded-lg border border-zinc-100 bg-zinc-50/70 space-y-1"
                >
                  <div className="flex items-center gap-2">
                    <ActionBadge action={a.action} />
                    <span className="text-sm font-medium text-zinc-800">
                      {a.fact}
                    </span>
                  </div>
                  {a.reason && (
                    <p className="text-xs text-zinc-500 pl-1">{a.reason}</p>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="bg-white border border-zinc-200 rounded-xl shadow-sm p-4 flex-1">
          <h2 className="font-semibold text-sm text-zinc-800 mb-3">
            Memories used for the last answer
          </h2>
          {usedMemories.length === 0 ? (
            <p className="text-xs text-zinc-400">
              No memories retrieved on the last turn.
            </p>
          ) : (
            <ul className="space-y-2">
              {usedMemories.map((m) => (
                <li
                  key={m.id}
                  className={`p-2.5 rounded-lg border text-xs ${
                    m.status === "archived"
                      ? "bg-zinc-50 border-zinc-200 text-zinc-500"
                      : "bg-emerald-50/40 border-emerald-200 text-zinc-800"
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-mono font-semibold">
                      {m.label || `[${m.status}]`}
                    </span>
                    <span className="text-zinc-400">{m.subject}</span>
                  </div>
                  <p className="text-sm">{m.text}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
