import { ChevronDown, Plus } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { ControllerFilters } from "@/components/controller-filters";
import { ControllerRefresh } from "@/components/controller-refresh";
import { ControllerSignIn, ControllerSignOut } from "@/components/controller-session";
import { ControllerStatus, LastSeen } from "@/components/controller-status";
import { SignalDeviceDetail } from "@/components/signal-device-detail";
import { Link } from "@/i18n/navigation";
import { ApiError, listDevices, summarizeDevices } from "@/lib/api/client";
import { readSession } from "@/lib/api/session";

const PAGE_SIZE = 25;

async function loadRegistry(q: string, page: number, status?: "online" | "offline") {
  const token = await readSession();
  if (!token) return null;
  try {
    const [devices, summary] = await Promise.all([
      listDevices(token, { q, status, offset: (page - 1) * PAGE_SIZE, limit: PAGE_SIZE + 1 }),
      summarizeDevices(token),
    ]);
    return { devices, summary };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

export default async function ControllersPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const query = await searchParams;
  const q = typeof query.q === "string" ? query.q.trim().slice(0, 128) : "";
  const number = typeof query.page === "string" ? Number(query.page) : 1;
  const page = Number.isSafeInteger(number) && number > 0 && number <= 10_000_000 ? number : 1;
  const status = query.status === "online" || query.status === "offline" ? query.status : undefined;
  const t = await getTranslations("controllers");
  const registry = await loadRegistry(q, page, status);

  const heading = (
    <div className="heading">
      <div><h1>{t("title")}</h1><p className="sub">{t("subtitle")}</p></div>
      {registry && <button className="button primary" disabled type="button" title={t("registrationUnavailable")}><Plus aria-hidden />{t("name")}</button>}
    </div>
  );
  if (!registry) return <ControllerSignIn />;

  const { devices, summary } = registry;
  const shown = devices.slice(0, PAGE_SIZE);
  const selected = query.device === undefined ? shown[0] : shown.find((device) => device.id === query.device);
  const to = (index = page, device?: string) => ({
    pathname: "/controllers",
    query: { ...(q ? { q } : {}), ...(status ? { status } : {}), ...(index !== 1 ? { page: index } : {}), ...(device ? { device } : {}) },
  });

  return (
    <>
      {heading}
      <div className="metrics">
        <div className="metric"><b>{summary.total}</b><span>{t("total")}</span></div>
        <div className="metric"><b className="green">{summary.online}</b><span>{t("online")}</span></div>
        <div className="metric"><b className="red">{summary.offline}</b><span>{t("offline")}</span></div>
        <div className="metric"><b className="amber" title={t("unreported")}>–</b><span>OTA</span></div>
      </div>
      <section className="workspace">
        <div className="toolbar">
          <h2>{t("allControllers")}</h2>
          <ControllerFilters q={q} status={status ?? ""} />
        </div>
        <div className="table-wrap">
          <table aria-label={t("title")}>
            <thead><tr>
              {(["name", "group", "model", "firmware", "link", "status"] as const).map((field) => <th scope="col" key={field}>{t(field)}</th>)}
              <th scope="col" aria-label={t("details")} />
            </tr></thead>
            <tbody>
              {shown.map((device) => (
                <tr key={device.id} className={selected?.id === device.id ? "selected" : undefined}>
                  <td className="mono">
                    <Link href={selected?.id === device.id ? to(page, "closed") : to(page, device.id)} className="row-btn" scroll={false} aria-expanded={selected?.id === device.id}>
                      {device.label}
                    </Link>
                    {device.label !== device.identifier && <span className="row-secondary">{device.identifier}</span>}
                  </td>
                  <td className="muted" title={t("unreported")}>–</td>
                  <td className="mono">{device.model ?? "–"}</td>
                  <td className="mono">{device.firmware_version ?? "–"}</td>
                  <td className="mono"><LastSeen value={device.last_seen} /></td>
                  <td><ControllerStatus status={device.status} /></td>
                  <td className="muted"><Link aria-label={t("detailsFor", { name: device.label })} href={to(page, device.id)} scroll={false}><ChevronDown aria-hidden /></Link></td>
                </tr>
              ))}
              {!shown.length && <tr><td colSpan={7} className="empty">{q || status ? t("noMatches") : page > 1 ? t("emptyPage") : t("empty")}</td></tr>}
            </tbody>
          </table>
        </div>
        <div className="foot">
          <span>{t("shown", { count: shown.length })}</span>
          <nav aria-label={t("pagination")} className="flex items-center gap-3">
            {page > 1 && <Link href={to(page - 1)}>{t("previous")}</Link>}
            <span className="mono">{page}{!q && !status ? ` / ${Math.max(1, Math.ceil(summary.total / PAGE_SIZE))}` : ""}</span>
            {devices.length > PAGE_SIZE && <Link href={to(page + 1)}>{t("next")}</Link>}
          </nav>
        </div>
      </section>
      {selected && <SignalDeviceDetail device={selected} close={to(page, "closed")} />}
      <div className="flex gap-2 pt-3"><ControllerRefresh /><ControllerSignOut /></div>
    </>
  );
}
