export const routing = { locales: ["ru", "en"], defaultLocale: "ru" } as const;

export type Locale = typeof routing.locales[number];

export function isLocale(value: string | undefined): value is Locale {
  return value === "ru" || value === "en";
}
