import { useEffect, useMemo, useState } from "react";

import { api } from "../api/client";
import type { components } from "../api/schema";
import type { FeatureCollection, IncidentFeature } from "../api/types";
import { useAuth } from "../auth";
import { type AlertArea, IncidentMap } from "../components/IncidentMap";
import { SosButton, SosCard, useSos } from "../components/Sos";
import { CATEGORIES, CATEGORY_COLORS, EMERGENCY_NUMBERS, timeAgo } from "../labels";
import { usePolling } from "../usePolling";

type Alert = components["schemas"]["Alert"];

/** Публичная карта: то, что видит гражданин (сервер уже скрыл лишнее и сдвинул точки). */
export function MapPage({ onLogin }: { onLogin: () => void }) {
  const { user } = useAuth();
  const [incidents, setIncidents] = useState<IncidentFeature[]>([]);
  const [loaded, setLoaded] = useState(false); // пока ответа нет, нельзя писать «здесь тихо»
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [bbox, setBbox] = useState<string | null>(null);
  const [categories, setCategories] = useState<string[]>([]);
  const [draft, setDraft] = useState<{ lat: number; lon: number } | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [picking, setPicking] = useState<"report" | "sos" | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const citizen = !user || user.role === "citizen"; // службам SOS ни к чему
  const sos = useSos(user && citizen ? user.id : null);

  const load = async () => {
    const query: Record<string, string> = {};
    if (bbox) query.bbox = bbox;
    if (categories.length) query.categories = categories.join(",");
    const [inc, al] = await Promise.all([
      api.GET("/api/v1/incidents/", { params: { query } }),
      api.GET("/api/v1/alerts/"),
    ]);
    if (inc.data) {
      setIncidents((inc.data as unknown as FeatureCollection).features);
      setLoaded(true);
    }
    if (al.data) setAlerts(al.data);
  };
  usePolling(load, 10_000, [bbox, categories.join(",")]);

  const alertAreas: AlertArea[] = useMemo(
    () =>
      alerts.flatMap((a) => {
        const area = a.area as unknown as { coordinates: [number, number][][] } | null;
        if (!area) return [];
        return [{ id: a.id, ring: area.coordinates[0].map(([lon, lat]) => [lat, lon]) }];
      }),
    [alerts],
  );

  const toggle = (c: string) => setCategories((prev) => (prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]));

  return (
    <div className="layout">
      <aside className="sidebar">
        <nav className="numbers" aria-label="Экстренные телефоны">
          {EMERGENCY_NUMBERS.map(([number, label]) => (
            <a key={number} href={`tel:${number}`}>
              <b>{number}</b>
              <span>{label}</span>
            </a>
          ))}
        </nav>

        <section>
          <h1>Что происходит в Бишкеке</h1>
          <p className="hint">Точки показаны примерно: точный адрес видят только службы.</p>
        </section>

        <div className="chips" role="group" aria-label="Показать категории">
          {CATEGORIES.map(([value, label]) => (
            <button key={value} className="chip" aria-pressed={categories.includes(value)} onClick={() => toggle(value)}>
              <span className="dot" style={{ background: CATEGORY_COLORS[value] }} />
              {label}
            </button>
          ))}
        </div>

        <section>
          <h2>{loaded ? `События на карте: ${incidents.length}` : "Загружаем события…"}</h2>
          {loaded && incidents.length === 0 && <p className="hint">Здесь тихо. Отодвиньте карту или снимите фильтр.</p>}
          <ul className="list">
            {incidents.map((f) => (
              <li key={f.id} className={f.id === selectedId ? "selected" : ""}>
                <button onClick={() => setSelectedId(f.id)}>
                  <span className="bar" style={{ background: CATEGORY_COLORS[f.properties.category] }} />
                  <span>
                    <strong>{f.properties.title || f.properties.category_label}</strong>
                    <span className="meta">
                      <span>{f.properties.status_label}</span>
                      <span>{timeAgo(f.properties.occurred_at)}</span>
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      </aside>

      <div className={picking ? "stage picking" : "stage"}>
        <IncidentMap
          incidents={incidents}
          alerts={alertAreas}
          selectedId={selectedId}
          draft={draft}
          showRadius
          showMyLocation
          onSelect={setSelectedId}
          onBoundsChange={setBbox}
          onMapClick={(lat, lon) => {
            if (!user) return;
            setPicking(null);
            if (picking === "sos") void sos.send(lat, lon);
            else setDraft({ lat, lon });
          }}
        />

        {alerts.length > 0 && (
          <div className="banners">
            {alerts.map((a) => (
              <div key={a.id} className="banner" role="alert">
                <div>
                  <strong>{a.headline}</strong>
                  <p>{a.description}</p>
                </div>
              </div>
            ))}
          </div>
        )}

        {!draft && (
          <div className="actions">
            {message && (
              <button className="toast" onClick={() => setMessage(null)}>
                {message}
              </button>
            )}
            {picking ? (
              <div className="prompt">
                {picking === "sos" ? "Нажмите на карту, где вы" : "Нажмите на карту, где это случилось"}
                <button onClick={() => setPicking(null)}>Отмена</button>
              </div>
            ) : (
              <>
                {citizen && (
                  <SosCard
                    sos={sos}
                    onLogin={onLogin}
                    onPickOnMap={() => {
                      sos.cancel();
                      setPicking("sos");
                    }}
                  />
                )}
                <div className="actions-row">
                  {citizen && !sos.active && !sos.step && <SosButton onFire={sos.start} />}
                  <button className="report" onClick={() => (user ? setPicking("report") : onLogin())}>
                    {user ? "Сообщить о происшествии" : "Войти и сообщить"}
                  </button>
                </div>
              </>
            )}
          </div>
        )}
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
      </div>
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
  const [photo, setPhoto] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!photo) return setPreview(null);
    const url = URL.createObjectURL(photo);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [photo]);

  const submit = async () => {
    setBusy(true);
    setError(null);
    const fields = { category: category as components["schemas"]["CategoryEnum"], description, lat: point.lat, lon: point.lon, accuracy_m: 50 };
    // С фото запрос уходит как multipart/form-data, без него — обычный JSON
    const form = new FormData();
    if (photo) {
      for (const [key, value] of Object.entries(fields)) form.set(key, String(value));
      form.set("photo", photo);
    }
    try {
      const result = await api.POST("/api/v1/reports/", {
        body: fields,
        ...(photo && { bodySerializer: () => form }),
      });
      if (result.response.ok) return onDone("Спасибо! Сообщение передано службам.");
      // Форму не закрываем: текст и фото не должны пропасть
      const problem = (result.error as { photo?: string[] } | undefined)?.photo?.[0];
      setError(problem ?? "Не удалось отправить сообщение");
    } catch {
      setError("Не удалось отправить сообщение. Проверьте связь");
    }
    setBusy(false);
  };

  return (
    <section className="sheet">
      <h2>Сообщить о происшествии</h2>
      <p className="hint">
        Место: {point.lat.toFixed(5)}, {point.lon.toFixed(5)}
      </p>
      <label>
        Что случилось
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          {CATEGORIES.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <label>
        Подробности
        <textarea value={description} onChange={(e) => setDescription(e.target.value)} />
      </label>
      <label>
        Фото (по желанию)
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={(e) => {
            setError(null);
            setPhoto(e.target.files?.[0] ?? null);
          }}
        />
      </label>
      {preview && <img className="photo-preview" src={preview} alt="Выбранное фото" />}
      {photo && <p className="hint">Фото увидят только службы.</p>}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="row">
        <button className="primary" disabled={busy} onClick={submit}>
          Отправить
        </button>
        <button onClick={onCancel}>Отмена</button>
      </div>
    </section>
  );
}
