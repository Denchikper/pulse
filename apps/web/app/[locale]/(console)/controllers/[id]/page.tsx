import { getTranslations } from "next-intl/server";
import { notFound } from "next/navigation";
import { ControllerRefresh } from "@/components/controller-refresh";
import { ControllerSignIn, ControllerSignOut } from "@/components/controller-session";
import { SignalDeviceDetail } from "@/components/signal-device-detail";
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
  if (!device) return <ControllerSignIn />;
  return (
    <>
      <div className="heading"><h1>{t("title")}</h1></div>
      <SignalDeviceDetail device={device} close={{ pathname: "/controllers" }} />
      <div className="flex gap-2 pt-3"><ControllerRefresh /><ControllerSignOut /></div>
    </>
  );
}
