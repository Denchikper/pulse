"use client";

import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";

export default function RouteError({ reset }: { reset: () => void }) {
  const t = useTranslations("states");
  return (
    <div className="space-y-4 rounded-xl border border-border bg-white p-5">
      <p role="alert">{t("error")}</p>
      <Button type="button" onClick={reset}>{t("retry")}</Button>
    </div>
  );
}
