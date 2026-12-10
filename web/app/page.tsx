"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import {
  ArrowUp,
  Loader2,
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
  const [sidebarTab, setSidebarTab] = useState<"chats" | "activity" | "used">("chats");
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
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 h-[calc(100vh-7.5rem)]">
      {/* Left Sidebar: Recent Chats / Activity / Used Toggle */}
      <aside className="lg:col-span-3 flex flex-col bg-white border border-zinc-200/80 rounded-2xl shadow-[0_1px_3px_rgba(0,0,0,0.04)] overflow-hidden">
        <div className="p-3 border-b border-zinc-100 space-y-2.5">
          <button
            onClick={handleNewChat}
            className="w-full flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-zinc-900 text-white text-xs font-medium hover:bg-zinc-800 cursor-pointer transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            New Chat
          </button>
          <div className="grid grid-cols-3 gap-1 bg-zinc-100 p-1 rounded-xl text-[11px] font-medium">
            <button
              onClick={() => setSidebarTab("chats")}
              className={`py-1.5 rounded-lg transition-colors cursor-pointer ${
                sidebarTab === "chats"
                  ? "bg-white text-zinc-900 shadow-xs"
                  : "text-zinc-500 hover:text-zinc-800"
              }`}
            >
              Chats
            </button>
            <button
              onClick={() => setSidebarTab("activity")}
              className={`py-1.5 rounded-lg transition-colors cursor-pointer ${
                sidebarTab === "activity"
                  ? "bg-white text-zinc-900 shadow-xs"
                  : "text-zinc-500 hover:text-zinc-800"
              }`}
            >
              Activity{lastActions.length > 0 ? ` (${lastActions.length})` : ""}
            </button>
            <button
              onClick={() => setSidebarTab("used")}
              className={`py-1.5 rounded-lg transition-colors cursor-pointer ${
                sidebarTab === "used"
                  ? "bg-white text-zinc-900 shadow-xs"
                  : "text-zinc-500 hover:text-zinc-800"
              }`}
            >
              Used{usedMemories.length > 0 ? ` (${usedMemories.length})` : ""}
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-2.5">
          {sidebarTab === "chats" && (
            <div className="space-y-0.5">
              {sessions.map((s) => {
                const isActive = s.id === activeId;
                return (
                  <div
                    key={s.id}
                    onClick={() => setActiveId(s.id)}
                    className={`group flex items-center justify-between gap-2 px-2.5 py-2 rounded-xl text-xs cursor-pointer transition-colors ${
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
                      className="opacity-0 group-hover:opacity-100 p-1 rounded-md hover:bg-zinc-200 text-zinc-400 hover:text-red-600 transition-opacity"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  </div>
                );
              })}
            </div>
          )}

          {sidebarTab === "activity" && (
            <div className="space-y-2">
              {lastActions.length === 0 ? (
                <p className="text-xs text-zinc-400 p-2">
                  No memory writes triggered on the last turn.
                </p>
              ) : (
                lastActions.map((a, idx) => (
                  <div
                    key={idx}
                    className="p-2.5 rounded-xl border border-zinc-100 bg-zinc-50/70 space-y-1"
                  >
                    <div className="flex items-center gap-2 flex-wrap">
                      <ActionBadge action={a.action} />
                      <span className="text-xs font-medium text-zinc-800">
                        {a.fact}
                      </span>
                    </div>
                    {a.reason && (
                      <p className="text-[11px] text-zinc-500">{a.reason}</p>
                    )}
                  </div>
                ))
              )}
            </div>
          )}

          {sidebarTab === "used" && (
            <div className="space-y-2">
              {usedMemories.length === 0 ? (
                <p className="text-xs text-zinc-400 p-2">
                  No memories retrieved on the last turn.
                </p>
              ) : (
                usedMemories.map((m) => (
                  <div
                    key={m.id}
                    className={`p-2.5 rounded-xl border text-xs ${
                      m.status === "archived"
                        ? "bg-zinc-50 border-zinc-200 text-zinc-500"
                        : "bg-emerald-50/40 border-emerald-200 text-zinc-800"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-mono font-semibold text-[11px]">
                        {m.label || `[${m.status}]`}
                      </span>
                      <span className="text-zinc-400 text-[11px]">
                        {m.subject}
                      </span>
                    </div>
                    <p className="text-xs">{m.text}</p>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </aside>

      {/* Main: Chat Playground */}
      <div className="lg:col-span-9 flex flex-col bg-white border border-zinc-200/80 rounded-2xl shadow-[0_1px_3px_rgba(0,0,0,0.04)] overflow-hidden">
        <div className="px-5 py-3 border-b border-zinc-100 flex items-center justify-between">
          <h1 className="font-semibold text-sm text-zinc-800 truncate">
            {activeSession?.title || "New Chat"}
          </h1>
          <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-zinc-100 text-zinc-600 font-medium shrink-0">
            Live Recall
          </span>
        </div>

        {messages.length === 0 ? (
          <div className="flex-1 flex flex-col items-center justify-center px-6 py-8">
            <div className="w-full max-w-xl space-y-6 text-center">
              <div className="space-y-1.5">
                <h2 className="text-2xl font-semibold tracking-tight text-zinc-900">
                  What would you like to remember?
                </h2>
                <p className="text-xs text-zinc-500">
                  Chat naturally — Recall retains, updates, and archives facts
                  in real time.
                </p>
              </div>

              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  handleSend();
                }}
                className="bg-white border border-zinc-200 rounded-2xl shadow-sm p-3 flex flex-col gap-2 focus-within:ring-2 focus-within:ring-zinc-900/10 focus-within:border-zinc-300 transition-all"
              >
                <textarea
                  ref={textareaRef}
                  rows={2}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      handleSend();
                    }
                  }}
                  placeholder="Tell Recall something about yourself..."
                  className="w-full px-1.5 py-1 text-sm text-zinc-900 placeholder:text-zinc-400 focus:outline-none resize-none overflow-y-auto max-h-40 leading-5"
                />
                <div className="flex items-center justify-between pt-1">
                  <span className="text-[11px] text-zinc-400">
                    Press Enter to send · Shift+Enter for new line
                  </span>
                  <button
                    type="submit"
                    disabled={!input.trim() || chatMut.isPending}
                    className="w-8 h-8 rounded-full bg-zinc-900 text-white flex items-center justify-center hover:bg-zinc-800 cursor-pointer disabled:opacity-35 disabled:cursor-not-allowed transition-colors"
                  >
                    {chatMut.isPending ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <ArrowUp className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </form>

              <div className="flex flex-wrap gap-2 justify-center">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => handleSend(s)}
                    className="text-xs px-3.5 py-1.5 rounded-full border border-zinc-200 bg-zinc-50/80 hover:bg-zinc-100 text-zinc-700 transition-colors cursor-pointer"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <>
            <div className="flex-1 overflow-y-auto p-5 space-y-3">
              {messages.map((m, i) => (
                <div
                  key={i}
                  className={`flex ${
                    m.role === "user" ? "justify-end" : "justify-start"
                  }`}
                >
                  <div
                    className={`max-w-[82%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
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
                <div className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-xl p-3">
                  Error: {(chatMut.error as Error).message}
                </div>
              )}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSend();
              }}
              className="p-3 border-t border-zinc-100 flex items-end gap-2 bg-white"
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
                className="flex-1 px-3.5 py-2 text-sm border border-zinc-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-zinc-900/15 focus:border-zinc-300 resize-none overflow-y-auto max-h-40 leading-5"
              />
              <button
                type="submit"
                disabled={!input.trim() || chatMut.isPending}
                className="w-9 h-9 rounded-xl bg-zinc-900 text-white flex items-center justify-center hover:bg-zinc-800 cursor-pointer disabled:opacity-35 disabled:cursor-not-allowed shrink-0 transition-colors"
              >
                {chatMut.isPending ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <ArrowUp className="w-4 h-4" />
                )}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
