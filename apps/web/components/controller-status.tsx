import { useFormatter, useTranslations } from "next-intl";
import type { Device } from "@/lib/api/client";

export function ControllerStatus({ status }: { status: Device["status"] }) {
  const t = useTranslations("controllers");
  const online = status === "online";
  return (
    <span className="inline-flex items-center gap-2 whitespace-nowrap text-sm font-medium">
      <span aria-hidden className={`size-2 rounded-full ${online ? "bg-emerald-600" : "bg-slate-400"}`} />
      {t(status)}
    </span>
  );
}

export function LastSeen({ value }: { value: Device["last_seen"] }) {
  const format = useFormatter();
  const t = useTranslations("controllers");
  if (!value) return t("neverSeen");
  return <time dateTime={value}>{format.dateTime(new Date(value), { dateStyle: "medium", timeStyle: "short", timeZone: "UTC" })}</time>;
}
