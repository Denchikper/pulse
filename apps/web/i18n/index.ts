import i18next from "i18next";
import { initReactI18next, useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";
import en from "@/messages/en.json";
import ru from "@/messages/ru.json";
import { isLocale, routing } from "./routing";

void i18next.use(initReactI18next).init({
  resources: { en: { translation: en }, ru: { translation: ru } },
  lng: routing.defaultLocale,
  fallbackLng: routing.defaultLocale,
  interpolation: { escapeValue: false },
  initAsync: false,
});

export function useLocale() {
  const { locale } = useParams();
  return isLocale(locale) ? locale : routing.defaultLocale;
}

export function useTranslations(section: keyof typeof en) {
  return useTranslation("translation", { lng: useLocale(), keyPrefix: section }).t;
}
