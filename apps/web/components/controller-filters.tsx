import { Search } from "lucide-react";
import { useTranslations } from "@/i18n";
import { useEffect, useRef } from "react";
import { useLocation, useNavigate } from "react-router-dom";

export function ControllerFilters({ q, status }: { q: string; status: string }) {
  const t = useTranslations("controllers");
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);

  function update(form: HTMLFormElement, delay = 0) {
    if (timer.current) clearTimeout(timer.current);
    const data = new FormData(form);
    const search = new URLSearchParams();
    const term = String(data.get("q") ?? "").trim();
    const filter = String(data.get("status") ?? "");
    if (term) search.set("q", term);
    if (filter) search.set("status", filter);
    timer.current = setTimeout(() => void navigate(search.size ? `${pathname}?${search}` : pathname, { replace: true }), delay);
  }

  return (
    <form className="filters" onSubmit={(event) => { event.preventDefault(); update(event.currentTarget); }}>
      <label className="search"><Search aria-hidden />
        <input type="search" name="q" defaultValue={q} maxLength={128} placeholder={t("search")} aria-label={t("searchLabel")}
          onChange={(event) => { if (event.currentTarget.form) update(event.currentTarget.form, 280); }} />
      </label>
      <select name="status" defaultValue={status} aria-label={t("status")} onChange={(event) => {
        if (event.currentTarget.form) update(event.currentTarget.form);
      }}>
        <option value="">{t("allStatuses")}</option>
        <option value="online">{t("online")}</option>
        <option value="offline">{t("offline")}</option>
        <option value="ota" disabled>OTA</option>
      </select>
    </form>
  );
}
