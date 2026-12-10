export const CATEGORY_COLORS: Record<string, string> = {
  fire: "#d9480f",
  flood: "#1c7ed6",
  accident: "#f59f00",
  storm: "#5f3dc4",
  medical: "#e03131",
  crime_violent: "#212529",
  crime_property: "#495057",
  sos: "#c2255c",
  other: "#868e96",
};

export const CATEGORIES: [string, string][] = [
  ["fire", "Пожар"],
  ["flood", "Подтопление"],
  ["accident", "ДТП"],
  ["storm", "Ураган"],
  ["medical", "Медицина"],
  ["crime_property", "Имущественное преступление"],
  ["other", "Другое"],
];

export const STATUS_ACTIONS: [string, string][] = [
  ["in_progress", "В работу"],
  ["resolved", "Закрыть"],
  ["false_alarm", "Ложный вызов"],
];

/** Бишкек, площадь Ала-Тоо */
export const CITY_CENTER: [number, number] = [42.874621, 74.612204];

export function timeAgo(iso: string): string {
  const minutes = Math.round((Date.now() - new Date(iso).getTime()) / 60000);
  if (minutes < 1) return "только что";
  if (minutes < 60) return `${minutes} мин назад`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} ч назад`;
  return new Date(iso).toLocaleDateString("ru-RU");
}
