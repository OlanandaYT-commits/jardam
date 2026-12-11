import "leaflet/dist/leaflet.css";

import { Fragment, useEffect } from "react";
import { Circle, CircleMarker, MapContainer, Marker, Polygon, Popup, TileLayer, useMap, useMapEvents } from "react-leaflet";

import type { IncidentFeature } from "../api/types";
import { t } from "../i18n";
import { CATEGORY_COLORS, categoryName, CITY_CENTER, statusName, timeAgo } from "../labels";
import { TranslationNote, useTr } from "../translate";
import { MapControls } from "./MapControls";
import { MyLocation } from "./MyLocation";
import { categoryPin } from "./pins";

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
    if (lat === undefined || lon === undefined) return;
    // Плавный перелёт, если человек не просил убрать движение
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) map.panTo([lat, lon], { animate: false });
    else map.flyTo([lat, lon], map.getZoom(), { duration: 0.6 });
  }, [map, lat, lon]);
  return null;
}

export function IncidentMap({ incidents, alerts = [], selectedId, draft, showRadius, showMyLocation, onMyPosition, onSelect, onMapClick, onBoundsChange }: Props) {
  const tr = useTr();
  const picked = incidents.find((f) => f.id === selectedId)?.geometry.coordinates;

  return (
    <MapContainer center={CITY_CENTER} zoom={13} className="map" zoomControl={false}>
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
            <Marker
              position={[lat, lon]}
              icon={categoryPin(p.category, p.severity, selected)}
              zIndexOffset={selected ? 1000 : 0}
              title={tr(p.title) || categoryName(p)}
              eventHandlers={{ click: () => onSelect?.(f.id) }}
            >
              <Popup>
                <strong>{tr(p.title) || categoryName(p)}</strong>
                <br />
                {categoryName(p)} · {statusName(p)}
                <br />
                {t("{time} · сообщений: {n}", { time: timeAgo(p.occurred_at), n: p.report_count })}
                {p.description && <span className="popup-text">{tr(p.description)}</span>}
                <TranslationNote texts={[p.title, p.description]} />
              </Popup>
            </Marker>
          </Fragment>
        );
      })}

      <MapControls>{showMyLocation && <MyLocation onPosition={onMyPosition} />}</MapControls>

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
