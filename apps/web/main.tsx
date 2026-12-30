import { useEffect } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, Navigate, Outlet, RouterProvider, useLoaderData, useParams, useRevalidator } from "react-router-dom";
import { useLocale, useTranslations } from "@/i18n";
import { isLocale } from "@/i18n/routing";
import { hasBrowserSession } from "@/lib/api/client";
import { SignalShell } from "@/components/shell-nav";
import Overview from "@/pages/overview";
import Settings from "@/pages/settings";
import Controllers, { registryLoader } from "@/pages/controllers";
import Controller, { deviceLoader } from "@/pages/controller";
import Missing from "@/pages/controller-not-found";
import Loading from "@/pages/loading";
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "@fontsource/ibm-plex-sans/700.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import "./app/globals.css";
import "./app/signal.css";

function Shell() {
  const { locale } = useParams();
  if (!isLocale(locale)) return <Navigate to="/ru" replace />;
  return <LocalizedShell />;
}

function LocalizedShell() {
  const locale = useLocale();
  useEffect(() => { document.documentElement.lang = locale; }, [locale]);
  const signedIn = useLoaderData<typeof hasBrowserSession>();
  const theme = document.cookie.split("; ").includes("pulse_theme=light") ? "light" : "dark";
  return <SignalShell initialTheme={theme} signedIn={signedIn}><Outlet /></SignalShell>;
}

function LoadError() {
  const t = useTranslations("states");
  const { revalidate, state } = useRevalidator();
  return <div role="alert">{t("error")} <button type="button" className="button" disabled={state !== "idle"} onClick={() => void revalidate()}>{t("retry")}</button></div>;
}

const router = createBrowserRouter([
  { path: "/", element: <Navigate to="/ru" replace /> },
  {
    path: "/:locale", element: <Shell />, loader: hasBrowserSession, hydrateFallbackElement: <Loading />,
    children: [
      { index: true, element: <Overview /> },
      { path: "settings", element: <Settings /> },
      { path: "controllers", element: <Controllers />, loader: registryLoader, errorElement: <LoadError /> },
      { path: "controllers/:id", element: <Controller />, loader: deviceLoader, errorElement: <LoadError /> },
      { path: "*", element: <Missing /> },
    ],
  },
]);

createRoot(document.getElementById("root")!).render(<RouterProvider router={router} />);
