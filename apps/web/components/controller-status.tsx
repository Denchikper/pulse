import { useLocale, useTranslations } from "@/i18n";
import type { Device } from "@/lib/api/client";

export function ControllerStatus({ status }: { status: Device["status"] }) {
  const t = useTranslations("controllers");
  const online = status === "online";
  return (
    <span className={`status ${online ? "green" : "red"}`}>{t(status)}</span>
  );
}

export function LastSeen({ value }: { value: Device["last_seen"] }) {
  const locale = useLocale();
  const t = useTranslations("controllers");
  if (!value) return t("neverSeen");
  return <time dateTime={value}>{new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short", timeZone: "UTC" }).format(new Date(value))}</time>;
}
