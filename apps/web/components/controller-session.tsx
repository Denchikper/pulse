"use client";

import { useActionState, useState } from "react";
import { useTranslations } from "next-intl";
import { login, logout } from "@/app/[locale]/(console)/controllers/actions";
import { Button } from "@/components/ui/button";

const input = "w-full rounded-md border border-border bg-white px-3 py-2 text-sm";

export function ControllerSignIn() {
  const t = useTranslations("controllers");
  const [state, action, pending] = useActionState(login, {});
  const [username, setUsername] = useState("");
  return (
    <form action={action} className="max-w-sm space-y-4 rounded-lg border border-border bg-white p-5">
      <h2 className="text-lg font-semibold">{t("signIn")}</h2>
      <label className="block space-y-1 text-sm font-medium">
        <span>{t("username")}</span>
        <input className={input} name="username" value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" required maxLength={64} />
      </label>
      <label className="block space-y-1 text-sm font-medium">
        <span>{t("password")}</span>
        <input className={input} type="password" name="password" autoComplete="current-password" required maxLength={256} />
      </label>
      {state.error && <p role="alert" className="text-sm text-red-800">{t(state.error)}</p>}
      <Button type="submit" disabled={pending}>{t("signIn")}</Button>
    </form>
  );
}

export function ControllerSignOut() {
  const t = useTranslations("controllers");
  const [state, action, pending] = useActionState(logout, {});
  return (
    <form action={action} className="flex flex-col items-start gap-1">
      <Button type="submit" disabled={pending} className="border border-border bg-white text-foreground hover:bg-muted">
        {t("signOut")}
      </Button>
      {state.error && <p role="alert" className="text-sm text-red-800">{t(state.error)}</p>}
    </form>
  );
}
