import { useState, type ReactNode } from "react";
import {
  Activity, CloudUpload, Cpu, FileCode, Layers, ListChecks, Moon, Settings, Sun,
} from "lucide-react";
import { SignOut } from "./controller-session";
import { useTranslations } from "@/i18n";
import { Link, usePathname } from "@/i18n/navigation";

const infrastructure = [
  ["controllers", Cpu], ["groups", Layers], ["firmware", CloudUpload], ["configs", FileCode],
] as const;
const system = [["operations", ListChecks], ["events", Activity], ["settings", Settings]] as const;
type Theme = "light" | "dark";

export function SignalShell({ children, initialTheme, signedIn }: {
  children: ReactNode;
  signedIn: boolean;
  initialTheme: Theme;
}) {
  const t = useTranslations("shell");
  const pathname = usePathname();

  const [theme, setTheme] = useState(initialTheme);
  const controllers = pathname.startsWith("/controllers");
  const settings = pathname === "/settings";

  function chooseTheme(value: Theme) {
    setTheme(value);
    document.cookie = `pulse_theme=${value}; Path=/; Max-Age=31536000; SameSite=Lax`;
  }

  return (
    <div className="signal-design" data-theme={theme}>
      <div className="shell">
        <Link href="/" className="brand">
          <img src="/pulse-icon.svg" width={38} height={38} alt="" />
          <strong>{t("brand")}</strong>
        </Link>
        <header className="top">
          <div className="top-tools">
            <div className="switch theme" role="group" aria-label={t("theme")}>
              <button type="button" aria-label={t("light")} aria-pressed={theme === "light"} onClick={() => chooseTheme("light")}><Sun aria-hidden /></button>
              <button type="button" aria-label={t("dark")} aria-pressed={theme === "dark"} onClick={() => chooseTheme("dark")}><Moon aria-hidden /></button>
            </div>
          </div>
        </header>
        <nav className="rail" aria-label={t("nav")}>
          <div className="nav-label">{t("infrastructure")}</div>
          {infrastructure.map(([key, Icon]) => key === "controllers" ? (
            <Link key={key} className="nav-item" href="/controllers" aria-current={controllers ? "page" : undefined}><Icon aria-hidden />{t(key)}</Link>
          ) : <button key={key} type="button" className="nav-item" disabled><Icon aria-hidden />{t(key)}</button>)}
          <div className="nav-label second">{t("system")}</div>
          {system.map(([key, Icon]) => key === "settings" ? (
            <Link key={key} className="nav-item" href="/settings" aria-current={settings ? "page" : undefined}><Icon aria-hidden />{t(key)}</Link>
          ) : <button key={key} type="button" className="nav-item" disabled><Icon aria-hidden />{t(key)}</button>)}
          {signedIn && <SignOut />}
        </nav>
        <main className="main">{children}</main>
      </div>
    </div>
  );
}
