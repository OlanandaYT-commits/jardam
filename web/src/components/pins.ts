import L from "leaflet";

import { ICON_BOX, ICON_PATHS } from "../icons";
import { CATEGORY_COLORS, categoryIcon } from "../labels";

const cache = new Map<string, L.DivIcon>();

/** Точка на карте: цветной кружок со значком категории. Выбранная крупнее. */
export function categoryPin(category: string, severity: number, selected: boolean): L.DivIcon {
  const size = selected ? 38 : 24 + Math.min(severity, 5);
  const key = `${category}|${size}|${selected}`;
  let pin = cache.get(key);
  if (!pin) {
    const color = CATEGORY_COLORS[category] ?? "#868e96";
    // Всё внутри — наши константы, чужого текста в разметке нет
    const html = `<span class="pin-dot${selected ? " selected" : ""}" style="background:${color}"><svg viewBox="${ICON_BOX}" fill="currentColor"><path d="${ICON_PATHS[categoryIcon(category)]}"/></svg></span>`;
    pin = L.divIcon({ html, className: "pin", iconSize: [size, size], popupAnchor: [0, -size / 2] });
    cache.set(key, pin);
  }
  return pin;
}
