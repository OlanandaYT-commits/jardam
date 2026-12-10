import { useMemo, useState } from "react";

import { api } from "../api/client";
import type { components } from "../api/schema";
import type { FeatureCollection, IncidentFeature } from "../api/types";
import { useAuth } from "../auth";
import { type AlertArea, IncidentMap } from "../components/IncidentMap";
import { CATEGORIES, CATEGORY_COLORS, timeAgo } from "../labels";
import { usePolling } from "../usePolling";

type Alert = components["schemas"]["Alert"];

/** Публичная карта: то, что видит гражданин (сервер уже скрыл лишнее и сдвинул точки). */
export function MapPage() {
  const { user } = useAuth();
  const [incidents, setIncidents] = useState<IncidentFeature[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [bbox, setBbox] = useState<string | null>(null);
  const [categories, setCategories] = useState<string[]>([]);
  const [draft, setDraft] = useState<{ lat: number; lon: number } | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const load = async () => {
    const query: Record<string, string> = {};
    if (bbox) query.bbox = bbox;
    if (categories.length) query.categories = categories.join(",");
    const [inc, al] = await Promise.all([
      api.GET("/api/v1/incidents/", { params: { query } }),
      api.GET("/api/v1/alerts/"),
    ]);
    if (inc.data) setIncidents((inc.data as unknown as FeatureCollection).features);
    if (al.data) setAlerts(al.data);
  };
  usePolling(load, 10_000, [bbox, categories.join(",")]);

  const alertAreas: AlertArea[] = useMemo(
    () =>
      alerts.flatMap((a) => {
        const area = a.area as unknown as { coordinates: [number, number][][] } | null;
        if (!area) return [];
        return [{ id: a.id, headline: a.headline, ring: area.coordinates[0].map(([lon, lat]) => [lat, lon]) }];
      }),
    [alerts],
  );

  const toggle = (c: string) => setCategories((prev) => (prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]));

  return (
    <div className="layout">
      <aside className="sidebar">
        {alerts.length > 0 && (
          <section>
            <h3>Предупреждения</h3>
            {alerts.map((a) => (
              <div key={a.id} className="alert">
                <strong>{a.headline}</strong>
                <p>{a.description}</p>
              </div>
            ))}
          </section>
        )}

        <section>
          <h3>Категории</h3>
          <div className="chips">
            {CATEGORIES.map(([value, label]) => (
              <button
                key={value}
                className={categories.includes(value) ? "chip active" : "chip"}
                style={{ borderColor: CATEGORY_COLORS[value] }}
                onClick={() => toggle(value)}
              >
                {label}
              </button>
            ))}
          </div>
        </section>

        <section>
          <h3>События ({incidents.length})</h3>
          <p className="hint">
            {user ? "Кликните по карте, чтобы сообщить о происшествии." : "Войдите, чтобы сообщать о происшествиях."}
            {" "}Точки показаны примерно: точный адрес видят только службы.
          </p>
          <ul className="list">
            {incidents.map((f) => (
              <li key={f.id}>
                <span className="dot" style={{ background: CATEGORY_COLORS[f.properties.category] }} />
                <div>
                  <strong>{f.properties.title || f.properties.category_label}</strong>
                  <small>
                    {f.properties.status_label} · {timeAgo(f.properties.occurred_at)}
                  </small>
                </div>
              </li>
            ))}
          </ul>
        </section>

        {draft && user && (
          <ReportForm
            point={draft}
            onDone={(text) => {
              setDraft(null);
              setMessage(text);
              void load();
            }}
            onCancel={() => setDraft(null)}
          />
        )}
        {message && <div className="toast" onClick={() => setMessage(null)}>{message}</div>}
      </aside>

      <IncidentMap
        incidents={incidents}
        alerts={alertAreas}
        showRadius
        onBoundsChange={setBbox}
        onMapClick={(lat, lon) => user && setDraft({ lat, lon })}
      />
    </div>
  );
}

function ReportForm({
  point,
  onDone,
  onCancel,
}: {
  point: { lat: number; lon: number };
  onDone: (message: string) => void;
  onCancel: () => void;
}) {
  const [category, setCategory] = useState("fire");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    const { response } = await api.POST("/api/v1/reports/", {
      body: { category: category as components["schemas"]["CategoryEnum"], description, lat: point.lat, lon: point.lon, accuracy_m: 50 },
    });
    setBusy(false);
    onDone(response.ok ? "Спасибо! Сообщение передано службам." : "Не удалось отправить сообщение");
  };

  return (
    <section className="card">
      <h3>Сообщить о происшествии</h3>
      <small>
        {point.lat.toFixed(5)}, {point.lon.toFixed(5)}
      </small>
      <select value={category} onChange={(e) => setCategory(e.target.value)}>
        {CATEGORIES.map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
      <textarea placeholder="Что случилось?" value={description} onChange={(e) => setDescription(e.target.value)} />
      <div className="row">
        <button className="primary" disabled={busy} onClick={submit}>
          Отправить
        </button>
        <button onClick={onCancel}>Отмена</button>
      </div>
    </section>
  );
}
