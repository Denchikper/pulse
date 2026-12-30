import { useTranslations } from "@/i18n";
import { useLoaderData, type LoaderFunctionArgs } from "react-router-dom";
import ControllerNotFound from "./controller-not-found";
import { ControllerRefresh } from "@/components/controller-refresh";
import { ControllerSignIn } from "@/components/controller-session";
import { SignalDeviceDetail } from "@/components/signal-device-detail";
import { ApiError, getDevice } from "@/lib/api/client";

async function loadDevice(id: string) {
  try {
    return await getDevice(id);
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    if (error instanceof ApiError && error.status === 404) return undefined;
    throw error;
  }
}

export async function deviceLoader({ params }: LoaderFunctionArgs) {
  const { id } = params;
  if (!id || !/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(id)) return { device: undefined };
  return { device: await loadDevice(id) };
}

export default function ControllerDetails() {
  const t = useTranslations("controllers");
  const { device } = useLoaderData<typeof deviceLoader>();
  if (device === undefined) return <ControllerNotFound />;
  if (!device) return <ControllerSignIn />;
  return (
    <>
      <div className="heading"><h1>{t("title")}</h1></div>
      <SignalDeviceDetail device={device} close={{ pathname: "/controllers" }} />
      <div className="flex gap-2 pt-3"><ControllerRefresh /></div>
    </>
  );
}
