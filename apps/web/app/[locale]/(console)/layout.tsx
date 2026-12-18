import type { ReactNode } from "react";
import { ShellNav } from "@/components/shell-nav";

export default function ConsoleLayout({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-dvh md:grid md:grid-cols-[15rem_minmax(0,1fr)]">
      <header className="flex flex-col gap-4 border-b border-border bg-white p-4 md:border-r md:border-b-0 md:p-6">
        <p className="text-xl font-semibold tracking-tight">Pulse</p>
        <ShellNav />
      </header>
      <main className="mx-auto w-full max-w-5xl min-w-0 p-4 sm:p-8 lg:p-12">{children}</main>
    </div>
  );
}
