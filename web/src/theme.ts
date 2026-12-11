import { useSyncExternalStore } from "react";

/** «jardam» — наши цвета; светлая и тёмная — палитры Нурамира. Сами цвета лежат в themes.css. */
export type Theme = "jardam" | "light" | "dark";

export const THEMES = [
  ["jardam", "Jardam"],
  ["light", "Светлая"],
  ["dark", "Тёмная"],
] as const;

const STORAGE = "jardam.theme";
/** Цвет верхней полосы браузера на телефоне. */
const BAR_COLORS: Record<Theme, string> = { jardam: "#10243e", light: "#f3ede4", dark: "#1f2126" };

export const parseTheme = (value: unknown): Theme => THEMES.find(([code]) => code === value)?.[0] ?? "jardam";

// В тестах (Node) нет ни страницы, ни памяти браузера
const inBrowser = typeof document !== "undefined";
let theme = parseTheme(inBrowser ? localStorage.getItem(STORAGE) : null);
const listeners = new Set<() => void>();

function apply() {
  document.documentElement.dataset.theme = theme;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", BAR_COLORS[theme]);
}

export function setTheme(next: Theme) {
  theme = next;
  localStorage.setItem(STORAGE, next);
  apply();
  listeners.forEach((notify) => notify());
}

export function useTheme(): Theme {
  return useSyncExternalStore(
    (notify) => {
      listeners.add(notify);
      return () => listeners.delete(notify);
    },
    () => theme,
  );
}

if (inBrowser) apply();
