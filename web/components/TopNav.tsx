"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { TimeTravel } from "./TimeTravel";

const LINKS = [
  { href: "/", label: "Chat" },
  { href: "/memories", label: "Memories" },
  { href: "/timeline", label: "Timeline" },
  { href: "/audit", label: "Audit" },
  { href: "/eval", label: "Eval" },
  { href: "/settings", label: "Settings" },
];

export function TopNav() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-30 border-b border-zinc-200 bg-white/95 backdrop-blur">
      <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between gap-4">
        <div className="flex items-center gap-6">
          <Link href="/" className="font-bold text-lg tracking-tight text-zinc-900">
            Recall
          </Link>
          <nav className="flex items-center gap-1">
            {LINKS.map((l) => {
              const active =
                l.href === "/" ? pathname === "/" : pathname.startsWith(l.href);
              return (
                <Link
                  key={l.href}
                  href={l.href}
                  className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                    active
                      ? "bg-zinc-900 text-white"
                      : "text-zinc-600 hover:text-zinc-900 hover:bg-zinc-100"
                  }`}
                >
                  {l.label}
                </Link>
              );
            })}
          </nav>
        </div>
        <TimeTravel />
      </div>
    </header>
  );
}
