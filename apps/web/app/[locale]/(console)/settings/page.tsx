import { getTranslations } from "next-intl/server";
import { SignalLanguageSetting } from "@/components/signal-language-setting";

export default async function SettingsPage() {
  const t = await getTranslations("settings");
  return (
    <>
      <div className="heading"><div><h1>{t("title")}</h1><p className="sub">{t("subtitle")}</p></div></div>
      <section className="workspace settings-form">
        <div className="settings-block">
          <h2>{t("general")}</h2>
          <SignalLanguageSetting />
        </div>
      </section>
    </>
  );
}
