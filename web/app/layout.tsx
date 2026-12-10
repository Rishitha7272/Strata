import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "@/components/Providers";
import { TopNav } from "@/components/TopNav";

export const metadata: Metadata = {
  title: "Recall — Memory Lifecycle UI",
  description: "Interactive demo and inspection UI for Recall long-term memory",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="bg-[#f8f9fb] text-zinc-900 min-h-screen antialiased">
        <Providers>
          <TopNav />
          <main className="max-w-[1440px] mx-auto px-6 py-5">{children}</main>
        </Providers>
      </body>
    </html>
  );
}
