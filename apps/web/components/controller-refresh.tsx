"use client";

import { useEffect, useTransition } from "react";
import { useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";

export function ControllerRefresh() {
  const router = useRouter();
  const t = useTranslations("controllers");
  const [pending, startTransition] = useTransition();

  useEffect(() => {
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") {
        startTransition(() => router.refresh());
      }
    }, 15_000);
    return () => window.clearInterval(timer);
  }, [router]);

  return (
    <Button
      type="button"
      disabled={pending}
      className="border border-border bg-white text-foreground hover:bg-muted"
      onClick={() => startTransition(() => router.refresh())}
    >
      {t("refresh")}
    </Button>
  );
}
