import { useEffect } from "react";
import { useRevalidator } from "react-router-dom";
import { useTranslations } from "@/i18n";
import { Button } from "@/components/ui/button";

export function ControllerRefresh() {
  const { revalidate, state } = useRevalidator();
  const t = useTranslations("controllers");

  useEffect(() => {
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") void revalidate();
    }, 15_000);
    return () => window.clearInterval(timer);
  }, [revalidate]);

  return (
    <Button type="button" disabled={state !== "idle"} className="button" onClick={() => void revalidate()}>
      {t("refresh")}
    </Button>
  );
}
