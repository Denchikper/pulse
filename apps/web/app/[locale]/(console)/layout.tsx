import type { ReactNode } from "react";
import { cookies } from "next/headers";
import { SignalShell } from "@/components/shell-nav";

export default async function ConsoleLayout({ children }: { children: ReactNode }) {
  const theme = (await cookies()).get("pulse_theme")?.value === "light" ? "light" : "dark";
  return <SignalShell initialTheme={theme}>{children}</SignalShell>;
}
