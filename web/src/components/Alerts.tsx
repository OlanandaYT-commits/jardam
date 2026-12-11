import { useEffect, useState } from "react";

import { api } from "../api/client";
import type { components } from "../api/schema";
import type { District } from "../district";
import { dateLocale, t, type TextKey } from "../i18n";
import { ALERT_KINDS, alertKindName, SEVERITY_LABELS } from "../labels";
import { TranslationNote, useTr } from "../translate";

export type AgencyAlert = components["schemas"]["AgencyAlert"];

const DURATIONS: [number, TextKey][] = [
  [3, "3 часа"],
  [12, "12 часов"],
  [24, "Сутки"],
  [72, "3 дня"],
];

const until = (iso: string | null | undefined) =>
  iso
    ? t("до {time}", {
        time: new Date(iso).toLocaleString(dateLocale(), { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }),
      })
    : t("без срока");

/** Действующие объявления на пульте. */
export function AlertList({ alerts, loaded, onChanged, onNew }: { alerts: AgencyAlert[]; loaded: boolean; onChanged: () => void; onNew: () => void }) {
  const [error, setError] = useState(false);
  const tr = useTr();

  const end = async (alert: AgencyAlert) => {
    if (!window.confirm(t("Снять объявление «{title}»?", { title: alert.headline }))) return;
    setError(false);
    try {
      const result = await api.POST("/api/v1/agency/alerts/{id}/end/", { params: { path: { id: alert.id } } });
      setError(!result.response.ok);
    } catch {
      setError(true);
    }
    onChanged();
  };

  return (
    <section>
      <div className="row between">
        <h2>{loaded ? t("Объявления: {n}", { n: alerts.length }) : t("Загружаем объявления…")}</h2>
        <button className="primary" onClick={onNew}>
          {t("Новое объявление")}
        </button>
      </div>
      {error && (
        <p className="error" role="alert">
          {t("Не удалось снять объявление")}
        </p>
      )}
      {loaded && alerts.length === 0 && <p className="hint">{t("Действующих объявлений нет.")}</p>}
      <ul className="alerts-list">
        {alerts.map((a) => (
          <li key={a.id}>
            <span className="grow">
              <strong>{tr(a.headline)}</strong>
              <span className="meta">
                <span>{alertKindName(a)}</span>
                <span>{a.district || t("Весь город")}</span>
                <span>{until(a.ends_at)}</span>
                <span>{a.source}</span>
              </span>
              <TranslationNote texts={[a.headline]} />
            </span>
            {a.can_end && <button onClick={() => end(a)}>{t("Снять")}</button>}
          </li>
        ))}
      </ul>
    </section>
  );
}

/** Форма нового объявления поверх карты пульта. */
export function AlertForm({ onDone, onCancel }: { onDone: () => void; onCancel: () => void }) {
  const [category, setCategory] = useState(ALERT_KINDS[0][0]);
  const [severity, setSeverity] = useState(2);
  const [headline, setHeadline] = useState("");
  const [description, setDescription] = useState("");
  const [district, setDistrict] = useState("");
  const [hours, setHours] = useState(12);
  const [districts, setDistricts] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    void api.GET("/api/v1/districts/").then(({ data }) => {
      if (data) setDistricts((data as unknown as { features: District[] }).features.map((f) => f.properties.name));
    });
  }, []);

  // Пустой заголовок — это название выбранного типа
  const defaultHeadline = t(ALERT_KINDS.find(([code]) => code === category)![1]);

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      const result = await api.POST("/api/v1/agency/alerts/", {
        body: {
          category: category as components["schemas"]["AlertKindEnum"],
          severity,
          headline: headline.trim() || defaultHeadline,
          description,
          district,
          ends_at: new Date(Date.now() + hours * 3_600_000).toISOString(),
        },
      });
      if (result.response.ok) return onDone();
      // Форму не закрываем: набранный текст не должен пропасть
      const problems = Object.values((result.error ?? {}) as Record<string, string | string[]>).flat();
      setError(problems.join(" ") || t("Не удалось опубликовать объявление"));
    } catch {
      setError(t("Не удалось опубликовать объявление"));
    }
    setBusy(false);
  };

  return (
    <section className="sheet">
      <h2>{t("Новое объявление")}</h2>
      <label>
        {t("Что объявляем")}
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          {ALERT_KINDS.map(([code, label]) => (
            <option key={code} value={code}>
              {t(label)}
            </option>
          ))}
        </select>
      </label>
      <label>
        {t("Уровень опасности")}
        <select value={severity} onChange={(e) => setSeverity(Number(e.target.value))}>
          {SEVERITY_LABELS.map(([value, label]) => (
            <option key={value} value={value}>
              {t(label)}
            </option>
          ))}
        </select>
      </label>
      <label>
        {t("Заголовок")}
        <input value={headline} maxLength={200} placeholder={defaultHeadline} onChange={(e) => setHeadline(e.target.value)} />
      </label>
      <label>
        {t("Что делать жителям")}
        <textarea value={description} maxLength={2000} onChange={(e) => setDescription(e.target.value)} />
      </label>
      <label>
        {t("Где")}
        <select value={district} onChange={(e) => setDistrict(e.target.value)}>
          <option value="">{t("Весь город")}</option>
          {districts.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <label>
        {t("Сколько действует")}
        <select value={hours} onChange={(e) => setHours(Number(e.target.value))}>
          {DURATIONS.map(([value, label]) => (
            <option key={value} value={value}>
              {t(label)}
            </option>
          ))}
        </select>
      </label>
      <p className="hint">{t("Объявление увидят все жители. Проверьте текст.")}</p>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="row">
        <button className="primary" disabled={busy} onClick={submit}>
          {t("Опубликовать")}
        </button>
        <button onClick={onCancel}>{t("Отмена")}</button>
      </div>
    </section>
  );
}
