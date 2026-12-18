"use client";

import { useLocale, useTranslations } from "next-intl";
import { Link, usePathname } from "@/i18n/navigation";
import { routing } from "@/i18n/routing";
import { cn } from "@/lib/utils";

const sections = [
  { href: "/", label: "overview" },
  { href: "/controllers", label: "controllers" },
] as const;

export function ShellNav() {
  const t = useTranslations("shell");
  const locale = useLocale();
  const pathname = usePathname();

  return (
    <div className="flex flex-col gap-4 md:min-h-0 md:flex-1">
      <nav aria-label={t("nav")} className="flex flex-wrap gap-1 md:flex-col">
        {sections.map(({ href, label }) => {
          const active = pathname === href || (href !== "/" && pathname.startsWith(`${href}/`));
          return (
            <Link
              key={href}
              href={href}
              aria-current={active ? "page" : undefined}
              className={cn("rounded-md px-3 py-2 text-sm hover:bg-muted", active && "bg-muted font-semibold")}
            >
              {t(label)}
            </Link>
          );
        })}
      </nav>
      <nav aria-label={t("language")} className="flex gap-2 md:mt-auto">
        {routing.locales.map((option) => (
          <Link
            key={option}
            href={pathname}
            locale={option}
            lang={option}
            hrefLang={option}
            aria-current={locale === option ? "true" : undefined}
            className={cn("rounded-md px-3 py-2 text-sm hover:bg-muted", locale === option && "bg-muted font-semibold")}
          >
            {option === "ru" ? "Русский" : "English"}
          </Link>
        ))}
      </nav>
    </div>
  );
}
