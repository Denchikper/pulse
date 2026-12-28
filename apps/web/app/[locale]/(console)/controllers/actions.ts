"use server";

import { cookies } from "next/headers";
import { ApiError, signIn, signOut } from "@/lib/api/client";
import { readSession, requiresSecureCookie, sessionCookie } from "@/lib/api/session";

type State = { error?: "credentials" | "unavailable" };

export async function login(_previous: State, form: FormData): Promise<State> {
  const username = form.get("username");
  const password = form.get("password");
  if (typeof username !== "string" || typeof password !== "string" || !username || !password ||
      username.length > 64 || password.length > 256) {
    return { error: "credentials" };
  }

  try {
    const session = await signIn({ username, password });
    (await cookies()).set(sessionCookie, session.access_token, {
      httpOnly: true,
      secure: requiresSecureCookie(),
      sameSite: "strict",
      path: "/",
      ...(form.get("remember") === "on" ? { expires: new Date(session.expires_at) } : {}),
    });
    return {};
  } catch (error) {
    return { error: error instanceof ApiError && error.status === 401 ? "credentials" : "unavailable" };
  }
}

export async function logout(): Promise<State> {
  const token = await readSession();
  if (token) {
    try {
      await signOut(token);
    } catch (error) {
      if (!(error instanceof ApiError && error.status === 401)) return { error: "unavailable" };
    }
  }
  (await cookies()).delete(sessionCookie);
  return {};
}
