import { dateLocale, t, type TextKey } from "./i18n";
import type { IconName } from "./icons";

export const CATEGORY_COLORS: Record<string, string> = {
  fire: "#d9480f",
  flood: "#1c7ed6",
  accident: "#f59f00",
  quake: "#8f5b34",
  mudflow: "#5c7c2f",
  gas_leak: "#0c8599",
  medical: "#e03131",
  crime_violent: "#212529",
  crime_property: "#495057",
  sos: "#c2255c",
  other: "#868e96",
};

// Те же значки, что в mobile/lib/categories.dart
const CATEGORY_ICONS: Record<string, IconName> = {
  fire: "local_fire_department",
  flood: "water",
  accident: "car_crash",
  quake: "domain_disabled",
  mudflow: "landslide",
  gas_leak: "gas_meter",
  medical: "medical_services",
  crime_violent: "local_police",
  crime_property: "local_police",
  sos: "sos",
};

export const categoryIcon = (category: string): IconName => CATEGORY_ICONS[category] ?? "report";

export const CATEGORIES: [string, TextKey][] = [
  ["fire", "Пожар"],
  ["flood", "Подтопление"],
  ["accident", "ДТП"],
  ["quake", "Разрушения после толчков"],
  ["mudflow", "Сель или оползень"],
  ["gas_leak", "Утечка газа"],
  ["medical", "Медицина"],
  ["crime_property", "Имущественное преступление"],
  ["other", "Другое"],
];

/** Типы официальных объявлений, как Alert.Kind на сервере. */
export const ALERT_KINDS: [string, TextKey][] = [
  ["earthquake", "Подземные толчки"],
  ["frost", "Сильный мороз"],
  ["heat", "Сильная жара"],
  ["snow_ice", "Снегопад и гололёд"],
  ["mudflow", "Сель и оползни"],
  ["avalanche", "Лавинная опасность"],
  ["smog", "Загрязнение воздуха"],
  ["wind", "Сильный ветер"],
  ["outage", "Отключение света, газа или воды"],
  ["flood", "Паводок"],
  ["other", "Другое"],
];

export const SEVERITY_LABELS: [number, TextKey][] = [
  [1, "Внимание"],
  [2, "Опасно"],
  [3, "Очень опасно"],
];

export const STATUS_ACTIONS: [string, TextKey][] = [
  ["in_progress", "В работу"],
  ["resolved", "Закрыть"],
  ["false_alarm", "Ложный вызов"],
];

export const ROLE_LABELS: Record<string, TextKey> = {
  citizen: "Житель",
  agency: "Служба",
  admin: "Администратор",
};

export const EMERGENCY_NUMBERS: [string, TextKey][] = [
  ["101", "пожарные"],
  ["102", "милиция"],
  ["103", "скорая"],
  ["112", "спасатели"],
];

const CATEGORY_NAMES: Record<string, TextKey> = {
  ...Object.fromEntries(CATEGORIES),
  crime_violent: "Насильственное преступление",
  sos: "SOS",
};

const STATUS_NAMES: Record<string, TextKey> = {
  new: "Новое",
  verified: "Подтверждено",
  in_progress: "В работе",
  resolved: "Закрыто",
  false_alarm: "Ложный вызов",
};

/** Сервер называет по-русски, поэтому переводим по коду. Незнакомое показываем как прислал сервер. */
export const categoryName = (p: { category: string; category_label: string }) =>
  CATEGORY_NAMES[p.category] ? t(CATEGORY_NAMES[p.category]) : p.category_label;

export const alertKindName = (a: { category: string; category_label: string }) => {
  const key = ALERT_KINDS.find(([code]) => code === a.category)?.[1];
  return key ? t(key) : a.category_label;
};

export const statusName = (p: { status: string; status_label: string }) =>
  STATUS_NAMES[p.status] ? t(STATUS_NAMES[p.status]) : p.status_label;

/** Секунды в «0:45», «12:03» или «2 ч». */
export function formatDuration(seconds: number): string {
  if (seconds >= 3600) return t("{n} ч", { n: Math.floor(seconds / 3600) });
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

/** Бишкек, площадь Ала-Тоо */
export const CITY_CENTER: [number, number] = [42.874621, 74.612204];

export function timeAgo(iso: string): string {
  const minutes = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (minutes < 1) return t("только что");
  if (minutes < 60) return t("{n} мин назад", { n: minutes });
  const hours = Math.round(minutes / 60);
  if (hours < 24) return t("{n} ч назад", { n: hours });
  return new Date(iso).toLocaleDateString(dateLocale());
}
