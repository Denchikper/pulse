"use client";

import { useLocale, useTranslations } from "next-intl";
import { useRouter } from "@/i18n/navigation";
import { hasLocale } from "next-intl";
import { routing } from "@/i18n/routing";

export function SignalLanguageSetting() {
  const locale = useLocale();
  const router = useRouter();
  const t = useTranslations("settings");

  return (
    <div className="settings-row">
      <label htmlFor="interface-language">{t("language")}</label>
      <select id="interface-language" value={locale} onChange={(event) => {
        const nextLocale = event.currentTarget.value;
        if (hasLocale(routing.locales, nextLocale)) router.replace("/settings", { locale: nextLocale });
      }}>
        <option value="ru" lang="ru">Русский</option>
        <option value="en" lang="en">English</option>
      </select>
    </div>
  );
}
