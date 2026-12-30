import type { components, paths } from "./schema";

type Login = paths["/admin/v1/auth/browser/login"]["post"];
type List = paths["/admin/v1/devices"]["get"];
type Detail = paths["/admin/v1/devices/{device_id}"]["get"];
export type Device = components["schemas"]["DeviceRead"];

export class ApiError extends Error {
  constructor(readonly status: number) {
    super(`Pulse API returned ${status}`);
  }
}

async function request<T>(
  path: string,
  options: { body?: object; method?: "GET" | "POST" } = {},
): Promise<T> {
  const headers = new Headers({ Accept: "application/json", "X-Pulse-Console": "1" });
  if (options.body) headers.set("Content-Type", "application/json");
  const response = await fetch(`/api${path}`, {
    method: options.method ?? "GET",
    headers,
    body: options.body ? JSON.stringify(options.body) : undefined,
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(8000),
  });
  if (!response.ok) throw new ApiError(response.status);
  if (response.status === 204) return undefined as T;
  return response.json();
}

export function signIn(body: Login["requestBody"]["content"]["application/json"]) {
  return request<void>("/admin/v1/auth/browser/login", {
    method: "POST",
    body,
  });
}

export function signOut() {
  return request<void>("/admin/v1/auth/browser/logout", { method: "POST" });
}

export function listDevices(query: NonNullable<List["parameters"]["query"]>) {
  const search = new URLSearchParams();
  if (query.status) search.set("status", query.status);
  if (query.q) search.set("q", query.q);
  if (query.offset) search.set("offset", String(query.offset));
  if (query.limit) search.set("limit", String(query.limit));
  return request<List["responses"][200]["content"]["application/json"]>(
    `/admin/v1/devices?${search}`
  );
}

export function getDevice(id: Detail["parameters"]["path"]["device_id"]) {
  return request<Detail["responses"][200]["content"]["application/json"]>(
    `/admin/v1/devices/${encodeURIComponent(id)}`
  );
}

export function summarizeDevices() {
  type Summary = paths["/admin/v1/devices/summary"]["get"];
  return request<Summary["responses"][200]["content"]["application/json"]>("/admin/v1/devices/summary");
}

export async function hasBrowserSession() {
  type Session = paths["/admin/v1/auth/me"]["get"]["responses"][200]["content"]["application/json"];
  try {
    await request<Session>("/admin/v1/auth/me");
    return true;
  } catch {
    return false;
  }
}
