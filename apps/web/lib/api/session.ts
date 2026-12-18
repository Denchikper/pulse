import "server-only";

import { cookies } from "next/headers";

export const sessionCookie = "pulse_admin_session";

export async function readSession() {
  return (await cookies()).get(sessionCookie)?.value;
}

export function requiresSecureCookie() {
  const site = process.env.PULSE_SITE_ADDRESS;
  const localHttp = site === "http://localhost" || site === "http://127.0.0.1";
  return process.env.NODE_ENV === "production" && !localHttp;
}
