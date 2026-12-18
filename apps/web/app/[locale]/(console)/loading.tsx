import { useTranslations } from "next-intl";

export default function Loading() {
  const t = useTranslations("states");
  return <p role="status" className="rounded-xl border border-border bg-white p-5">{t("loading")}</p>;
}
