import { Link as RouterLink, useLocation, useNavigate, type LinkProps } from "react-router-dom";
import { useLocale } from "@/i18n";
import type { Locale } from "./routing";

type LocalHref = string | { pathname: string; query?: Record<string, string | number> };

function localized(href: LocalHref, locale: Locale) {
  if (typeof href === "string") return `/${locale}${href === "/" ? "" : href}`;
  const search = new URLSearchParams(Object.entries(href.query ?? {}).map(([key, value]) => [key, String(value)]));
  return `/${locale}${href.pathname}${search.size ? `?${search}` : ""}`;
}

export function Link({ href, locale, ...props }: Omit<LinkProps, "to"> & { href: LocalHref; locale?: Locale }) {
  const currentLocale = useLocale();
  return <RouterLink {...props} to={localized(href, locale ?? currentLocale)} />;
}

export function usePathname() {
  return useLocation().pathname.replace(/^\/(ru|en)(?=\/|$)/, "") || "/";
}

export function useRouter() {
  const navigate = useNavigate();
  return {
    replace: (href: LocalHref, { locale }: { locale: Locale }) => navigate(localized(href, locale), { replace: true }),
  };
}
