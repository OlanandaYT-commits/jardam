import "leaflet/dist/leaflet.css";

import { Fragment, useEffect } from "react";
import { Circle, CircleMarker, MapContainer, Polygon, Popup, TileLayer, useMap, useMapEvents } from "react-leaflet";

import type { IncidentFeature } from "../api/types";
import { t } from "../i18n";
import { CATEGORY_COLORS, categoryName, CITY_CENTER, statusName, timeAgo } from "../labels";
import { MyLocation } from "./MyLocation";

export interface AlertArea {
  id: string;
  rings: [number, number][][]; // по кольцу [lat, lon] на каждую часть зоны
}

interface Props {
  incidents: IncidentFeature[];
  alerts?: AlertArea[];
  selectedId?: string | null;
  draft?: { lat: number; lon: number } | null;
  showRadius?: boolean;
  showMyLocation?: boolean;
  onMyPosition?: (lat: number, lon: number) => void;
  onSelect?: (id: string) => void;
  onMapClick?: (lat: number, lon: number) => void;
  onBoundsChange?: (bbox: string) => void;
}

function MapEvents({ onMapClick, onBoundsChange }: Pick<Props, "onMapClick" | "onBoundsChange">) {
  const map = useMapEvents({
    click(e) {
      onMapClick?.(e.latlng.lat, e.latlng.lng);
    },
    moveend() {
      const b = map.getBounds();
      onBoundsChange?.([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()].map((n) => n.toFixed(5)).join(","));
    },
  });
  return null;
}

/** Следит за размером блока карты и подводит выбранное событие в центр. */
function MapSync({ target }: { target?: [number, number] }) {
  const map = useMap();
  useEffect(() => {
    const observer = new ResizeObserver(() => map.invalidateSize());
    observer.observe(map.getContainer());
    return () => observer.disconnect();
  }, [map]);
  const [lat, lon] = target ?? [];
  useEffect(() => {
    if (lat !== undefined && lon !== undefined) map.panTo([lat, lon]);
  }, [map, lat, lon]);
  return null;
}

export function IncidentMap({ incidents, alerts = [], selectedId, draft, showRadius, showMyLocation, onMyPosition, onSelect, onMapClick, onBoundsChange }: Props) {
  const picked = incidents.find((f) => f.id === selectedId)?.geometry.coordinates;

  return (
    <MapContainer center={CITY_CENTER} zoom={13} className="map">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <MapEvents onMapClick={onMapClick} onBoundsChange={onBoundsChange} />
      <MapSync target={picked ? [picked[1], picked[0]] : undefined} />

      {alerts.flatMap((a) =>
        // Не перехватывает клики: внутри зоны тоже можно отметить место происшествия
        a.rings.map((ring, i) => (
          <Polygon
            key={`${a.id}-${i}`}
            positions={ring}
            interactive={false}
            pathOptions={{ color: "#5f3dc4", weight: 1, fillOpacity: 0.06, dashArray: "6 6" }}
          />
        )),
      )}

      {incidents.map((f) => {
        const [lon, lat] = f.geometry.coordinates;
        const p = f.properties;
        const color = CATEGORY_COLORS[p.category] ?? "#868e96";
        const selected = f.id === selectedId;
        return (
          <Fragment key={f.id}>
            {showRadius && (
              <Circle
                center={[lat, lon]}
                radius={p.public_radius_m}
                pathOptions={{ color, weight: 1, fillOpacity: 0.08 }}
              />
            )}
            <CircleMarker
              center={[lat, lon]}
              radius={selected ? 12 : 6 + Math.min(p.severity, 5)}
              pathOptions={{ color: selected ? "#000" : color, fillColor: color, fillOpacity: 0.85, weight: selected ? 3 : 1 }}
              eventHandlers={{ click: () => onSelect?.(f.id) }}
            >
              <Popup>
                <strong>{p.title || categoryName(p)}</strong>
                <br />
                {categoryName(p)} · {statusName(p)}
                <br />
                {t("{time} · сообщений: {n}", { time: timeAgo(p.occurred_at), n: p.report_count })}
              </Popup>
            </CircleMarker>
          </Fragment>
        );
      })}

      {showMyLocation && <MyLocation onPosition={onMyPosition} />}

      {draft && (
        <CircleMarker
          center={[draft.lat, draft.lon]}
          radius={11}
          interactive={false}
          pathOptions={{ color: "#10243e", weight: 5, fillColor: "#fff", fillOpacity: 1 }}
        />
      )}
    </MapContainer>
  );
}
