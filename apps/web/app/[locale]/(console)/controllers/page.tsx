import Form from "next/form";
import { getTranslations } from "next-intl/server";
import { ControllerRefresh } from "@/components/controller-refresh";
import { ControllerSignIn, ControllerSignOut } from "@/components/controller-session";
import { ControllerStatus, LastSeen } from "@/components/controller-status";
import { Button } from "@/components/ui/button";
import { Link } from "@/i18n/navigation";
import { ApiError, listDevices } from "@/lib/api/client";
import { readSession } from "@/lib/api/session";

const PAGE_SIZE = 25;

async function getDevices(q: string, page: number) {
  const token = await readSession();
  if (!token) return null;
  try {
    return await listDevices(token, { q, offset: (page - 1) * PAGE_SIZE, limit: PAGE_SIZE + 1 });
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

export default async function ControllersPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string | string[]; page?: string | string[] }>;
}) {
  const query = await searchParams;
  const q = typeof query.q === "string" ? query.q.trim().slice(0, 128) : "";
  const number = typeof query.page === "string" ? Number(query.page) : 1;
  const page = Number.isSafeInteger(number) && number > 0 && number <= 10_000_000 ? number : 1;
  const t = await getTranslations("controllers");
  const devices = await getDevices(q, page);
  const title = <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{t("title")}</h1>;

  if (!devices) return <section className="space-y-5">{title}<ControllerSignIn /></section>;

  const linkToPage = (index: number) => ({
    pathname: "/controllers",
    query: { ...(q ? { q } : {}), ...(index !== 1 ? { page: index } : {}) },
  });

  return (
    <section className="space-y-5">
      <header className="flex flex-wrap items-start justify-between gap-3">
        {title}
        <ControllerSignOut />
      </header>

      <div className="rounded-lg border border-border bg-white">
        <div className="flex flex-wrap items-end justify-between gap-3 p-4">
          <Form action="" className="flex min-w-0 flex-wrap items-end gap-2">
            <label className="block min-w-0 space-y-1 text-sm font-medium">
              <span>{t("searchLabel")}</span>
              <input
                key={q}
                name="q"
                type="search"
                defaultValue={q}
                maxLength={128}
                placeholder={t("searchHint")}
                className="h-10 w-full rounded-md border border-border px-3 text-sm sm:w-60"
              />
            </label>
            <Button type="submit">{t("search")}</Button>
          </Form>
          <ControllerRefresh />
        </div>

        {devices.length ? (
          <table aria-label={t("title")} className="w-full table-fixed border-collapse border-t border-border text-left text-sm">
            <thead className="bg-background text-xs text-slate-700">
              <tr>
                <th scope="col" className="w-7/12 px-4 py-3 sm:w-auto">{t("name")}</th>
                <th scope="col" className="px-4 py-3 sm:w-28">{t("status")}</th>
                <th scope="col" className="hidden px-4 py-3 sm:table-cell sm:w-28">{t("firmware")}</th>
                <th scope="col" className="hidden px-4 py-3 md:table-cell md:w-44">{t("lastSeen")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {devices.slice(0, PAGE_SIZE).map((device) => (
                <tr key={device.id}>
                  <th scope="row" className="px-4 py-3 font-normal">
                    <Link href={`/controllers/${device.id}`} className="break-all font-semibold text-primary hover:underline">
                      {device.label}
                    </Link>
                    <div className="mt-0.5 break-all text-xs text-slate-600">{device.identifier}</div>
                  </th>
                  <td className="px-4 py-3"><ControllerStatus status={device.status} /></td>
                  <td className="hidden break-all px-4 py-3 sm:table-cell">{device.firmware_version ?? t("unreported")}</td>
                  <td className="hidden px-4 py-3 tabular-nums md:table-cell"><LastSeen value={device.last_seen} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p role="status" className="border-t border-border px-4 py-8 text-sm text-slate-700">
            {q ? t("noMatches") : page > 1 ? t("emptyPage") : t("empty")}
          </p>
        )}

        {(page > 1 || devices.length > PAGE_SIZE) && (
          <nav aria-label={t("pagination")} className="flex flex-wrap items-center justify-between gap-3 border-t border-border p-4 text-sm">
            <span>{t("page", { page })}</span>
            <div className="flex gap-4">
              {page > 1 && <Link href={linkToPage(page - 1)} className="font-medium text-primary underline">{t("previous")}</Link>}
              {devices.length > PAGE_SIZE && <Link href={linkToPage(page + 1)} className="font-medium text-primary underline">{t("next")}</Link>}
            </div>
          </nav>
        )}
      </div>
    </section>
  );
}
