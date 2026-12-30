import { useActionState, useState } from "react";
import { Eye, EyeOff, LogOut, ShieldCheck, UserRound } from "lucide-react";
import { useLocale, useTranslations } from "@/i18n";
import { Link, usePathname } from "@/i18n/navigation";
import { routing } from "@/i18n/routing";
import { login, logout } from "@/lib/api/session";
import { useRevalidator } from "react-router-dom";

export function ControllerSignIn() {
  const t = useTranslations("auth");
  const shell = useTranslations("shell");
  const errors = useTranslations("controllers");
  const locale = useLocale();
  const pathname = usePathname();
  const { revalidate } = useRevalidator();
  const [state, action, pending] = useActionState(async (previous: Parameters<typeof login>[0], form: FormData) => {
    const result = await login(previous, form);
    if (!result.error) await revalidate();
    return result;
  }, {});
  const [username, setUsername] = useState("");
  const [passwordVisible, setPasswordVisible] = useState(false);

  return (
    <div className="signal-auth">
      <aside className="signal-auth-brand">
        <div className="signal-auth-lockup">
          <img src="/pulse-icon.svg" width={38} height={38} alt="" />
          <div><strong>{shell("brand")}</strong><p>{t("tagline")}</p></div>
        </div>
        <div className="signal-auth-intro">
          <h2>{t("headline")}</h2>
          <p><ShieldCheck aria-hidden />{t("secureConnection")}</p>
        </div>
        <small>{t("deployment")}</small>
      </aside>

      <section className="signal-auth-content" aria-labelledby="signal-auth-title">
        <nav className="switch signal-auth-language" aria-label={shell("language")}>
          {routing.locales.map((option) => (
            <Link key={option} href={pathname} locale={option} lang={option} hrefLang={option}
              aria-current={locale === option ? "true" : undefined}>
              {option.toUpperCase()}
            </Link>
          ))}
        </nav>

        <form action={action} className="signal-auth-form">
          <h1 id="signal-auth-title">{t("title")}</h1>
          <p className="signal-auth-subtitle">{t("subtitle")}</p>
          <div className="signal-auth-field">
            <label htmlFor="signal-username">{errors("username")}</label>
            <div className="signal-auth-input">
              <input id="signal-username" name="username" value={username}
                onChange={(event) => setUsername(event.target.value)} autoComplete="username" required maxLength={64} />
              <UserRound aria-hidden />
            </div>
          </div>
          <div className="signal-auth-field">
            <label htmlFor="signal-password">{errors("password")}</label>
            <div className="signal-auth-input">
              <input id="signal-password" type={passwordVisible ? "text" : "password"} name="password"
                autoComplete="current-password" required maxLength={256} />
              <button type="button" aria-label={t(passwordVisible ? "hidePassword" : "showPassword")}
                onClick={() => setPasswordVisible((visible) => !visible)}>
                {passwordVisible ? <EyeOff aria-hidden /> : <Eye aria-hidden />}
              </button>
            </div>
          </div>
          <label className="signal-auth-remember"><input type="checkbox" name="remember" />{t("remember")}</label>
          {state.error && <p role="alert" className="signal-error">{errors(state.error)}</p>}
          <button type="submit" disabled={pending} className="button primary">{errors("signIn")}</button>
          <p className="signal-auth-help">{t("help")}</p>
        </form>
        <small>{shell("brand")}</small>
      </section>
    </div>
  );
}

export function SignOut() {
  const t = useTranslations("controllers");
  const { revalidate } = useRevalidator();
  const [state, action, pending] = useActionState(async () => {
    const result = await logout();
    if (!result.error) await revalidate();
    return result;
  }, {});
  return (
    <form action={action} className="rail-sign-out">
      <button type="submit" disabled={pending} className="nav-item">
        <LogOut aria-hidden />
        {t("signOut")}
      </button>
      {state.error && <p role="alert" className="signal-error">{t(state.error)}</p>}
    </form>
  );
}
