import { useLocale, useTranslations } from "@/i18n";
import { useRouter } from "@/i18n/navigation";
import { isLocale } from "@/i18n/routing";

export function SignalLanguageSetting() {
  const locale = useLocale();
  const router = useRouter();
  const t = useTranslations("settings");

  return (
    <div className="settings-row">
      <label htmlFor="interface-language">{t("language")}</label>
      <select id="interface-language" value={locale} onChange={(event) => {
        const nextLocale = event.currentTarget.value;
        if (isLocale(nextLocale)) router.replace("/settings", { locale: nextLocale });
      }}>
        <option value="ru" lang="ru">Русский</option>
        <option value="en" lang="en">English</option>
      </select>
    </div>
  );
}
