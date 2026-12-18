"use client";

import { useRouter } from "next/navigation";
import { useTransition } from "react";
import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";

export default function RouteError({ reset }: { reset: () => void }) {
  const t = useTranslations("states");
  const router = useRouter();
  const [pending, startTransition] = useTransition();
  return (
    <div className="space-y-4 rounded-xl border border-border bg-white p-5">
      <p role="alert">{t("error")}</p>
      <Button type="button" disabled={pending} onClick={() => startTransition(() => { router.refresh(); reset(); })}>{t("retry")}</Button>
    </div>
  );
}
