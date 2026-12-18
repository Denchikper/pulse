import { getTranslations } from "next-intl/server";
import { notFound } from "next/navigation";
import { ControllerRefresh } from "@/components/controller-refresh";
import { ControllerSignIn, ControllerSignOut } from "@/components/controller-session";
import { ControllerStatus, LastSeen } from "@/components/controller-status";
import { Link } from "@/i18n/navigation";
import { ApiError, getDevice } from "@/lib/api/client";
import { readSession } from "@/lib/api/session";

async function loadDevice(id: string) {
  const token = await readSession();
  if (!token) return null;
  try {
    return await getDevice(token, id);
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }
}

export default async function ControllerDetails({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(id)) notFound();
  const t = await getTranslations("controllers");
  const device = await loadDevice(id);
  const back = <Link href="/controllers" className="text-sm font-medium text-primary underline">{t("back")}</Link>;
  if (!device) return <section className="space-y-4">{back}<h1 className="text-2xl font-semibold">{t("title")}</h1><ControllerSignIn /></section>;

  const fields = [
    [t("identifier"), device.identifier],
    [t("profile"), device.profile_code],
    [t("firmware"), device.firmware_version ?? t("unreported")],
    [t("protocol"), device.protocol_version ?? t("unreported")],
    [t("appliedRevision"), device.applied_revision ?? t("unreported")],
  ];
  return (
    <section className="space-y-5">
      {back}
      <header className="flex flex-wrap items-start justify-between gap-3">
        <h1 className="min-w-0 break-all text-2xl font-semibold tracking-tight sm:text-3xl">{device.label}</h1>
        <ControllerSignOut />
      </header>
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-white p-4">
        <ControllerStatus status={device.status} />
        <p className="text-sm text-slate-700">{t("lastSeen")}: <LastSeen value={device.last_seen} /></p>
        <ControllerRefresh />
      </div>
      <dl className="divide-y divide-border rounded-lg border border-border bg-white">
        {fields.map(([label, value]) => (
          <div key={label} className="grid gap-1 px-4 py-3 text-sm sm:grid-cols-[12rem_minmax(0,1fr)]">
            <dt className="text-slate-600">{label}</dt>
            <dd className="break-all font-medium">{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
