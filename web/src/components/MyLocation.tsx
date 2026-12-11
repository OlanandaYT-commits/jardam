import L from "leaflet";
import { useEffect, useRef, useState } from "react";
import { Circle, CircleMarker, useMap } from "react-leaflet";

import { t } from "../i18n";

interface Position {
  lat: number;
  lon: number;
  accuracy: number;
}

/** «Где я»: точка и круг точности. Положение остаётся в браузере и на сервер не отправляется. */
export function MyLocation({ onPosition }: { onPosition?: (lat: number, lon: number) => void }) {
  const map = useMap();
  const button = useRef<HTMLDivElement>(null);
  const [watching, setWatching] = useState(false);
  const [position, setPosition] = useState<Position | null>(null);
  const [failed, setFailed] = useState(false);
  const center = useRef(false); // подвести карту при следующем ответе

  // Клик по кнопке не должен отмечать на карте место происшествия
  useEffect(() => {
    if (button.current) L.DomEvent.disableClickPropagation(button.current);
  }, []);

  // Разрешение уже дано — показываем сразу, без нажатия
  useEffect(() => {
    void navigator.permissions?.query({ name: "geolocation" }).then((p) => {
      if (p.state === "granted") setWatching(true);
    });
  }, []);

  useEffect(() => {
    if (!watching) return;
    const watch = navigator.geolocation.watchPosition(
      ({ coords }) => {
        setFailed(false);
        setPosition({ lat: coords.latitude, lon: coords.longitude, accuracy: coords.accuracy });
        if (center.current) {
          center.current = false;
          map.setView([coords.latitude, coords.longitude], coords.accuracy > 500 ? 14 : 17);
        }
      },
      (error) => {
        if (error.code === error.TIMEOUT) return; // ждём дальше
        setFailed(true);
        setPosition(null);
        setWatching(false);
      },
      { enableHighAccuracy: true, maximumAge: 10_000 },
    );
    return () => navigator.geolocation.clearWatch(watch);
  }, [map, watching]);

  useEffect(() => {
    if (position) onPosition?.(position.lat, position.lon);
  }, [position, onPosition]);

  const locate = () => {
    if (!navigator.geolocation) return setFailed(true);
    setFailed(false);
    if (position) map.setView([position.lat, position.lon], Math.max(map.getZoom(), 17));
    else center.current = true;
    setWatching(true);
  };

  return (
    <>
      <div ref={button} className="locate">
        <button onClick={locate} aria-label={t("Показать, где я")} title={t("Показать, где я")}>
          ◎
        </button>
        <span role="status">
          {failed
            ? t("Геолокация недоступна")
            : position
              ? t("точность ±{n} м", { n: Math.round(position.accuracy) })
              : watching && t("ищем вас…")}
        </span>
      </div>
      {position && (
        <>
          <Circle
            center={[position.lat, position.lon]}
            radius={position.accuracy}
            interactive={false}
            pathOptions={{ color: "#1767a8", weight: 1, fillOpacity: 0.1 }}
          />
          <CircleMarker
            center={[position.lat, position.lon]}
            radius={8}
            interactive={false}
            pathOptions={{ color: "#fff", weight: 3, fillColor: "#1767a8", fillOpacity: 1 }}
          />
        </>
      )}
    </>
  );
}
