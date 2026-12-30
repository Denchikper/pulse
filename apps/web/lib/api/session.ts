import { ApiError, signIn, signOut } from "@/lib/api/client";

type State = { error?: "credentials" | "unavailable" };

export async function login(_previous: State, form: FormData): Promise<State> {
  const username = form.get("username");
  const password = form.get("password");
  if (typeof username !== "string" || typeof password !== "string" || !username || !password ||
      username.length > 64 || password.length > 256) {
    return { error: "credentials" };
  }

  try {
    await signIn({ username, password, remember: form.get("remember") === "on" });
    return {};
  } catch (error) {
    return { error: error instanceof ApiError && error.status === 401 ? "credentials" : "unavailable" };
  }
}

export async function logout(): Promise<State> {
  try {
    await signOut();
    return {};
  } catch {
    return { error: "unavailable" };
  }
}
