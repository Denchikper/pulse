import { getTranslations } from "next-intl/server";
import { Link } from "@/i18n/navigation";

export default async function ControllerNotFound() {
  const t = await getTranslations("controllers");
  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">{t("missing")}</h1>
      <Link href="/controllers" className="text-sm font-medium text-primary underline">{t("back")}</Link>
    </section>
  );
}
