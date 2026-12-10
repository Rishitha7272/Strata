"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import {
  Send,
  Loader2,
  Sparkles,
  Plus,
  MessageSquare,
  Trash2,
} from "lucide-react";
import { api } from "@/lib/api";
import type { Action, Memory } from "@/lib/types";
import { ActionBadge } from "@/components/ActionBadge";

interface Message {
  role: "user" | "assistant";
  content: string;
}

interface ChatSession {
  id: string;
  title: string;
  messages: Message[];
  lastActions: Action[];
  usedMemories: Memory[];
  updatedAt: string;
}

const STORAGE_KEY = "recall_chat_sessions_v1";

const SUGGESTIONS = [
  "I live in Chennai and drink coffee every morning.",
  "I moved to Bangalore and quit coffee.",
  "Where did I live before?",
];

function createEmptySession(): ChatSession {
  return {
    id: `chat_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
    title: "New Chat",
    messages: [],
    lastActions: [],
    usedMemories: [],
    updatedAt: new Date().toISOString(),
  };
}

export default function ChatPage() {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeId, setActiveId] = useState<string>("");
  const [input, setInput] = useState("");
  const [hydrated, setHydrated] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [input]);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as ChatSession[];
        if (Array.isArray(parsed) && parsed.length > 0) {
          setSessions(parsed);
          setActiveId(parsed[0].id);
          setHydrated(true);
          return;
        }
      }
    } catch {
      // ignore storage errors
    }
    const first = createEmptySession();
    setSessions([first]);
    setActiveId(first.id);
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
    } catch {
      // ignore storage errors
    }
  }, [sessions, hydrated]);

  const activeSession =
    sessions.find((s) => s.id === activeId) || sessions[0] || null;
  const messages = activeSession?.messages || [];
  const lastActions = activeSession?.lastActions || [];
  const usedMemories = activeSession?.usedMemories || [];

  const updateActiveSession = (updater: (s: ChatSession) => ChatSession) => {
    setSessions((prev) =>
      prev.map((s) => (s.id === activeId ? updater(s) : s))
    );
  };

  const chatMut = useMutation({
    mutationFn: ({
      text,
      history,
    }: {
      text: string;
      history: Message[];
    }) => api.chat(text, history),
    onSuccess: (data) => {
      updateActiveSession((s) => ({
        ...s,
        messages: [...s.messages, { role: "assistant", content: data.reply }],
        lastActions: data.actions || [],
        usedMemories: data.used_memories || [],
        updatedAt: new Date().toISOString(),
      }));
    },
  });

  const handleSend = (text?: string) => {
    const msg = (text ?? input).trim();
    if (!msg || chatMut.isPending || !activeSession) return;
    const historySnapshot = activeSession.messages;
    updateActiveSession((s) => ({
      ...s,
      title:
        s.messages.length === 0
          ? msg.slice(0, 36) + (msg.length > 36 ? "…" : "")
          : s.title,
      messages: [...s.messages, { role: "user", content: msg }],
      updatedAt: new Date().toISOString(),
    }));
    if (!text) setInput("");
    chatMut.mutate({ text: msg, history: historySnapshot });
  };

  const handleNewChat = () => {
    const fresh = createEmptySession();
    setSessions((prev) => [fresh, ...prev]);
    setActiveId(fresh.id);
    setInput("");
  };

  const handleDeleteChat = (id: string) => {
    setSessions((prev) => {
      const next = prev.filter((s) => s.id !== id);
      if (next.length === 0) {
        const fresh = createEmptySession();
        setActiveId(fresh.id);
        return [fresh];
      }
      if (id === activeId) {
        setActiveId(next[0].id);
      }
      return next;
    });
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 h-[calc(100vh-8rem)]">
      {/* Left Sidebar: Recent Chats */}
      <aside className="lg:col-span-2 flex flex-col bg-white border border-zinc-200 rounded-xl shadow-sm overflow-hidden">
        <div className="p-3 border-b border-zinc-200">
          <button
            onClick={handleNewChat}
            className="w-full flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-zinc-900 text-white text-xs font-medium hover:bg-zinc-800 cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            New Chat
          </button>
        </div>
        <div className="px-3 pt-3 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
          Recent Chats
        </div>
        <div className="flex-1 overflow-y-auto px-2 pb-2 space-y-1">
          {sessions.map((s) => {
            const isActive = s.id === activeId;
            return (
              <div
                key={s.id}
                onClick={() => setActiveId(s.id)}
                className={`group flex items-center justify-between gap-2 px-2.5 py-2 rounded-lg text-xs cursor-pointer transition-colors ${
                  isActive
                    ? "bg-zinc-100 text-zinc-900 font-medium"
                    : "text-zinc-600 hover:bg-zinc-50 hover:text-zinc-900"
                }`}
              >
                <div className="flex items-center gap-2 min-w-0">
                  <MessageSquare className="w-3.5 h-3.5 shrink-0 text-zinc-400" />
                  <span className="truncate">{s.title}</span>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    handleDeleteChat(s.id);
                  }}
                  title="Delete chat"
                  className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-zinc-200 text-zinc-400 hover:text-red-600 transition-opacity"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            );
          })}
        </div>
      </aside>

      {/* Center: Chat Pane */}
      <div className="lg:col-span-6 flex flex-col bg-white border border-zinc-200 rounded-xl shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-zinc-200 flex items-center justify-between bg-zinc-50/50">
          <h1 className="font-semibold text-sm text-zinc-800 truncate">
            {activeSession?.title || "Chat Playground"}
          </h1>
          <span className="text-xs text-zinc-500 shrink-0">
            Live Recall loop
          </span>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {messages.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-center px-4">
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
                    className="text-xs px-3 py-1.5 rounded-full border border-zinc-200 bg-zinc-50 hover:bg-zinc-100 text-zinc-700 transition-colors cursor-pointer"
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
                className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm ${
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
          className="p-3 border-t border-zinc-200 flex items-end gap-2 bg-white"
        >
          <textarea
            ref={textareaRef}
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleSend();
              }
            }}
            placeholder="Tell Recall something..."
            className="flex-1 px-3.5 py-2 text-sm border border-zinc-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-zinc-900 resize-none overflow-y-auto max-h-40 leading-5"
          />
          <button
            type="submit"
            disabled={!input.trim() || chatMut.isPending}
            className="px-4 py-2 bg-zinc-900 text-white rounded-lg text-sm font-medium hover:bg-zinc-800 cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-1.5 shrink-0"
          >
            {chatMut.isPending ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
            )}
            Send
          </button>
        </form>
      </div>

      {/* Right: Activity Panel */}
      <div className="lg:col-span-4 flex flex-col gap-4 overflow-y-auto">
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
