import { useTranslations } from "next-intl";

export function SectionPanel() {
  const t = useTranslations("overview");
  return (
    <section className="space-y-5">
      <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{t("title")}</h1>
      <p className="rounded-xl border border-border bg-white p-5 text-sm leading-relaxed sm:p-7">
        {t("description")}
      </p>
    </section>
  );
}
