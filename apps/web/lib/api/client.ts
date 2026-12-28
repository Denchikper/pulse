import "server-only";

import type { components, paths } from "./schema";

type Login = paths["/admin/v1/auth/login"]["post"];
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
  options: { token?: string; body?: object; method?: "GET" | "POST" } = {},
): Promise<T> {
  const base = process.env.PULSE_WEB_API_URL ?? "http://127.0.0.1:8000";
  const headers = new Headers({ Accept: "application/json" });
  if (options.token) headers.set("Authorization", `Bearer ${options.token}`);
  if (options.body) headers.set("Content-Type", "application/json");
  const response = await fetch(`${base.replace(/\/$/, "")}${path}`, {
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
  return request<Login["responses"][200]["content"]["application/json"]>("/admin/v1/auth/login", {
    method: "POST",
    body,
  });
}

export function signOut(token: string) {
  return request<void>("/admin/v1/auth/logout", { method: "POST", token });
}

export function listDevices(token: string, query: NonNullable<List["parameters"]["query"]>) {
  const search = new URLSearchParams();
  if (query.status) search.set("status", query.status);
  if (query.q) search.set("q", query.q);
  if (query.offset) search.set("offset", String(query.offset));
  if (query.limit) search.set("limit", String(query.limit));
  return request<List["responses"][200]["content"]["application/json"]>(
    `/admin/v1/devices?${search}`,
    { token },
  );
}

export function getDevice(token: string, id: Detail["parameters"]["path"]["device_id"]) {
  return request<Detail["responses"][200]["content"]["application/json"]>(
    `/admin/v1/devices/${encodeURIComponent(id)}`,
    { token },
  );
}

export function summarizeDevices(token: string) {
  type Summary = paths["/admin/v1/devices/summary"]["get"];
  return request<Summary["responses"][200]["content"]["application/json"]>("/admin/v1/devices/summary", { token });
}
