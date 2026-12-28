import { ChevronDown } from "lucide-react";
import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import type { Device } from "@/lib/api/client";
import { ControllerStatus, LastSeen } from "./controller-status";

export function SignalDeviceDetail({ device, close }: {
  device: Device;
  close: { pathname: string; query?: Record<string, string | number> };
}) {
  const t = useTranslations("controllers");
  const missing = t("unreported");
  const groups = [
    { title: t("device"), rows: [[t("identifier"), device.identifier], [t("model"), device.model ?? missing], [t("profile"), device.profile_code]] },
    { title: t("connection"), rows: [[t("lastSeen"), <LastSeen key="seen" value={device.last_seen} />], [t("protocol"), device.protocol_version ?? missing]] },
    { title: t("configuration"), rows: [[t("firmware"), device.firmware_version ?? missing], [t("appliedRevision"), device.applied_revision ?? missing]] },
  ];

  return (
    <section className="detail" aria-label={device.label}>
      <div className="detail-head">
        <div className="detail-title"><h2>{device.label}</h2><ControllerStatus status={device.status} /></div>
        <div className="detail-actions">
          <Link href={close} className="button" aria-label={t("collapse")}><ChevronDown aria-hidden /></Link>
        </div>
      </div>
      <div className="detail-body">
        {groups.map(({ title, rows }) => (
          <section className="detail-group" key={title}>
            <h3>{title}</h3>
            <dl>{rows.map(([label, value]) => (
              <div className="pair" key={String(label)}><dt>{label}</dt><dd className="mono">{value}</dd></div>
            ))}</dl>
          </section>
        ))}
      </div>
    </section>
  );
}
