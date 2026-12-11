import L from "leaflet";
import { type ReactNode, useEffect, useRef } from "react";
import { useMap } from "react-leaflet";

import { t } from "../i18n";
import { Icon } from "../icons";

/** «+», «−» и «где я» — справа по центру карты, под большой палец. */
export function MapControls({ children }: { children?: ReactNode }) {
  const map = useMap();
  const root = useRef<HTMLDivElement>(null);

  // Клик по кнопкам не должен отмечать на карте место происшествия
  useEffect(() => {
    if (!root.current) return;
    L.DomEvent.disableClickPropagation(root.current);
    L.DomEvent.disableScrollPropagation(root.current);
  }, []);

  return (
    <div ref={root} className="map-controls">
      <button onClick={() => map.zoomIn()} aria-label={t("Приблизить")} title={t("Приблизить")}>
        <Icon name="add" />
      </button>
      <button onClick={() => map.zoomOut()} aria-label={t("Отдалить")} title={t("Отдалить")}>
        <Icon name="remove" />
      </button>
      {children}
    </div>
  );
}
