import { useTranslations } from "@/i18n";
import { SignalLanguageSetting } from "@/components/signal-language-setting";

export default function SettingsPage() {
  const t = useTranslations("settings");

  return (
    <>
      <div className="heading"><h1>{t("title")}</h1></div>
      <section className="workspace settings-form">
        <div className="settings-block">
          <h2>{t("general")}</h2>
          <SignalLanguageSetting />
        </div>
      </section>
    </>
  );
}
