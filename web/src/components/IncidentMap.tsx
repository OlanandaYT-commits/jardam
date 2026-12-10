import "leaflet/dist/leaflet.css";

import { Fragment } from "react";
import { Circle, CircleMarker, MapContainer, Polygon, Popup, TileLayer, useMapEvents } from "react-leaflet";

import type { IncidentFeature } from "../api/types";
import { CATEGORY_COLORS, CITY_CENTER, timeAgo } from "../labels";

export interface AlertArea {
  id: string;
  headline: string;
  ring: [number, number][]; // [lat, lon]
}

interface Props {
  incidents: IncidentFeature[];
  alerts?: AlertArea[];
  selectedId?: string | null;
  showRadius?: boolean;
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

export function IncidentMap({ incidents, alerts = [], selectedId, showRadius, onSelect, onMapClick, onBoundsChange }: Props) {
  return (
    <MapContainer center={CITY_CENTER} zoom={13} className="map">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <MapEvents onMapClick={onMapClick} onBoundsChange={onBoundsChange} />

      {alerts.map((a) => (
        <Polygon
          key={a.id}
          positions={a.ring}
          pathOptions={{ color: "#5f3dc4", weight: 1, fillOpacity: 0.06, dashArray: "6 6" }}
        >
          <Popup>{a.headline}</Popup>
        </Polygon>
      ))}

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
                <strong>{p.title || p.category_label}</strong>
                <br />
                {p.category_label} · {p.status_label}
                <br />
                {timeAgo(p.occurred_at)} · сообщений: {p.report_count}
              </Popup>
            </CircleMarker>
          </Fragment>
        );
      })}
    </MapContainer>
  );
}
