import { useCallback, useEffect, useMemo, useState } from "react";

import { alertRings } from "../alertArea";
import { api } from "../api/client";
import type { components } from "../api/schema";
import type { FeatureCollection, IncidentFeature } from "../api/types";
import { useAuth } from "../auth";
import { CategoryBadge } from "../components/CategoryBadge";
import { type AlertArea, IncidentMap } from "../components/IncidentMap";
import { SidebarDrawer } from "../components/SidebarDrawer";
import { SosButton, SosCard, useSos } from "../components/Sos";
import { type District, findDistrict } from "../district";
import { t, type TextKey } from "../i18n";
import { Icon } from "../icons";
import { alertKindName, CATEGORIES, categoryName, EMERGENCY_NUMBERS, statusName, timeAgo } from "../labels";
import { mapQuery } from "../mapQuery";
import { TranslationNote, useAutoTranslate, useTr } from "../translate";
import type { TextSource } from "../translationStore";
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
  const [message, setMessage] = useState<TextKey | null>(null);
  const [picking, setPicking] = useState<"report" | "sos" | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const citizen = !user || user.role === "citizen"; // службам SOS ни к чему
  const sos = useSos(user && citizen ? user.id : null);
  const [showClosed, setShowClosed] = useState(false);

  // Новости своего района: границы берём с сервера, а свой район находим на устройстве
  const [districts, setDistricts] = useState<District[]>([]);
  const [position, setPosition] = useState<[number, number] | null>(null);
  const [wholeCity, setWholeCity] = useState(false);
  useEffect(() => {
    void api.GET("/api/v1/districts/").then(({ data }) => {
      if (data) setDistricts((data as unknown as { features: District[] }).features);
    });
  }, []);
  const onMyPosition = useCallback((lat: number, lon: number) => setPosition([lat, lon]), []);
  const myDistrict = useMemo(() => (position ? findDistrict(districts, ...position) : null), [districts, position]);
  const district = citizen && !wholeCity ? myDistrict : null;

  const load = async () => {
    const query = mapQuery({ bbox, categories, privileged: !citizen, showClosed, district });
    const [inc, al] = await Promise.all([
      api.GET("/api/v1/incidents/", { params: { query } }),
      api.GET("/api/v1/alerts/", { params: { query: district ? { district } : {} } as never }),
    ]);
    if (inc.data) {
      setIncidents((inc.data as unknown as FeatureCollection).features);
      setLoaded(true);
    }
    if (al.data) setAlerts(al.data);
  };
  usePolling(load, 10_000, [bbox, categories.join(","), citizen, showClosed, district]);

  const alertAreas: AlertArea[] = useMemo(() => alerts.map((a) => ({ id: a.id, rings: alertRings(a.area) })), [alerts]);

  const sources = useMemo<TextSource[]>(
    () => [
      ...alerts.map((a) => ({ kind: "alert" as const, id: a.id, texts: { headline: a.headline, description: a.description ?? "" } })),
      ...incidents.map((f) => ({ kind: "incident" as const, id: f.id, texts: { title: f.properties.title, description: f.properties.description } })),
    ],
    [alerts, incidents],
  );
  useAutoTranslate(sources);
  const tr = useTr();

  const toggle = (c: string) => setCategories((prev) => (prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]));

  return (
    <div className="layout">
      <SidebarDrawer label={loaded ? t("Что происходит · {n}", { n: incidents.length }) : t("Что происходит")}>
        <nav className="numbers" aria-label={t("Экстренные телефоны")}>
          {EMERGENCY_NUMBERS.map(([number, label]) => (
            <a key={number} href={`tel:${number}`}>
              <b>
                <Icon name="call" size={14} />
                {number}
              </b>
              <span>{t(label)}</span>
            </a>
          ))}
        </nav>

        <section>
          <h1>{t("Что происходит в Бишкеке")}</h1>
          <p className="hint">{t("Точки показаны примерно: точный адрес видят только службы.")}</p>
        </section>

        <div className="chips" role="group" aria-label={t("Показать категории")}>
          {CATEGORIES.map(([value, label]) => (
            <button key={value} className="chip" aria-pressed={categories.includes(value)} onClick={() => toggle(value)}>
              <CategoryBadge category={value} size={20} />
              {t(label)}
            </button>
          ))}
        </div>

        <section>
          <div className="row between">
            <h2>
              {!loaded
                ? t("Загружаем события…")
                : district
                  ? t("{district}: событий — {n}", { district, n: incidents.length })
                  : t("События на карте: {n}", { n: incidents.length })}
            </h2>
            {!citizen && (
              <label className="hint">
                <input type="checkbox" checked={showClosed} onChange={(e) => setShowClosed(e.target.checked)} /> {t("показать закрытые")}
              </label>
            )}
          </div>
          {citizen && myDistrict && (
            <button className="chip" aria-pressed={!wholeCity} onClick={() => setWholeCity(!wholeCity)}>
              {t("Только мой район: {district}", { district: myDistrict })}
            </button>
          )}
          {citizen && !position && <p className="hint">{t("Нажмите «Где я» на карте, чтобы видеть новости своего района.")}</p>}
          {citizen && position && districts.length > 0 && !myDistrict && (
            <p className="hint">{t("Вы вне районов Бишкека: новости по областям пока не подключены.")}</p>
          )}
          {loaded && incidents.length === 0 && <p className="hint">{t("Здесь тихо. Отодвиньте карту или снимите фильтр.")}</p>}
          <ul className="list">
            {incidents.map((f) => (
              <li key={f.id} className={f.id === selectedId ? "selected" : ""}>
                <button onClick={() => setSelectedId(f.id)}>
                  <CategoryBadge category={f.properties.category} />
                  <span>
                    <strong>{tr(f.properties.title) || categoryName(f.properties)}</strong>
                    <span className="meta">
                      <span>{statusName(f.properties)}</span>
                      <span>{timeAgo(f.properties.occurred_at)}</span>
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      </SidebarDrawer>

      <div className={picking ? "stage picking" : "stage"}>
        <IncidentMap
          incidents={incidents}
          alerts={alertAreas}
          selectedId={selectedId}
          draft={draft}
          showRadius
          showMyLocation
          onMyPosition={onMyPosition}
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
              <div key={a.id} className={`banner sev-${a.severity}`} role="alert">
                <div>
                  <span className="banner-meta">
                    {[alertKindName(a), a.district, a.source].filter(Boolean).join(" · ")}
                  </span>
                  <strong>
                    <Icon name="warning_amber" size={18} />
                    {tr(a.headline)}
                  </strong>
                  <p>{tr(a.description ?? "")}</p>
                  <TranslationNote texts={[a.headline, a.description]} />
                </div>
              </div>
            ))}
          </div>
        )}

        {!draft && (
          <div className="actions">
            {message && (
              <button className="toast" onClick={() => setMessage(null)}>
                {t(message)}
              </button>
            )}
            {picking ? (
              <div className="prompt">
                {picking === "sos" ? t("Нажмите на карту, где вы") : t("Нажмите на карту, где это случилось")}
                <button onClick={() => setPicking(null)}>{t("Отмена")}</button>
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
                    <Icon name="add_alert" />
                    {user ? t("Сообщить о происшествии") : t("Войти и сообщить")}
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
  onDone: (message: TextKey) => void;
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
      setError(problem ?? t("Не удалось отправить сообщение"));
    } catch {
      setError(t("Не удалось отправить сообщение. Проверьте связь"));
    }
    setBusy(false);
  };

  return (
    <section className="sheet">
      <h2>{t("Сообщить о происшествии")}</h2>
      <p className="hint">
        {t("Место: {place}", { place: `${point.lat.toFixed(5)}, ${point.lon.toFixed(5)}` })}
      </p>
      <label>
        {t("Что случилось")}
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          {CATEGORIES.map(([value, label]) => (
            <option key={value} value={value}>
              {t(label)}
            </option>
          ))}
        </select>
      </label>
      <label>
        {t("Подробности")}
        <textarea value={description} onChange={(e) => setDescription(e.target.value)} />
      </label>
      <label>
        {t("Фото (по желанию)")}
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          onChange={(e) => {
            setError(null);
            setPhoto(e.target.files?.[0] ?? null);
          }}
        />
      </label>
      {preview && <img className="photo-preview" src={preview} alt={t("Выбранное фото")} />}
      {photo && <p className="hint">{t("Фото увидят только службы.")}</p>}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="row">
        <button className="primary" disabled={busy} onClick={submit}>
          {t("Отправить")}
        </button>
        <button onClick={onCancel}>{t("Отмена")}</button>
      </div>
    </section>
  );
}
