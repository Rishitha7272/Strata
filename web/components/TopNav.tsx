"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { TimeTravel } from "./TimeTravel";

const LINKS = [
  { href: "/", label: "Chat" },
  { href: "/memories", label: "Memories" },
  { href: "/timeline", label: "Timeline" },
  { href: "/audit", label: "Audit" },
  { href: "/settings", label: "Settings" },
];

function RecallLogo() {
  return (
    <svg
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="shrink-0"
    >
      <rect width="24" height="24" rx="7" fill="#18181b" />
      <path
        d="M12 5.5L13.75 10.25L18.5 12L13.75 13.75L12 18.5L10.25 13.75L5.5 12L10.25 10.25L12 5.5Z"
        fill="white"
      />
    </svg>
  );
}

export function TopNav() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-30 border-b border-zinc-200/80 bg-white/90 backdrop-blur">
      <div className="max-w-[1440px] mx-auto px-6 h-14 flex items-center justify-between gap-4">
        <div className="flex items-center gap-6">
          <Link
            href="/"
            className="flex items-center gap-2 font-semibold text-base tracking-tight text-zinc-900"
          >
            <RecallLogo />
            <span>Recall</span>
          </Link>
          <nav className="flex items-center gap-1">
            {LINKS.map((l) => {
              const active =
                l.href === "/" ? pathname === "/" : pathname.startsWith(l.href);
              return (
                <Link
                  key={l.href}
                  href={l.href}
                  className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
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
