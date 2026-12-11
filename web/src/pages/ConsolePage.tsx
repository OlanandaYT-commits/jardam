import { useEffect, useMemo, useState } from "react";

import { alertRings } from "../alertArea";
import { api } from "../api/client";
import type { components } from "../api/schema";
import type { AgencyStats, FeatureCollection, IncidentFeature } from "../api/types";
import { useAuth } from "../auth";
import { type AgencyAlert, AlertForm, AlertList } from "../components/Alerts";
import { CategoryBadge } from "../components/CategoryBadge";
import { IncidentMap } from "../components/IncidentMap";
import { SidebarDrawer } from "../components/SidebarDrawer";
import { t } from "../i18n";
import { categoryName, formatDuration, STATUS_ACTIONS, statusName, timeAgo } from "../labels";
import { ACTIVE_STATUSES } from "../mapQuery";
import { TranslationNote, useAutoTranslate, useTr } from "../translate";
import type { TextSource } from "../translationStore";
import { usePolling } from "../usePolling";

type Dispatch = components["schemas"]["Dispatch"];

const isOpenSos = (f: IncidentFeature) =>
  f.properties.category === "sos" && f.properties.status !== "resolved" && f.properties.status !== "false_alarm";

/** Пульт ведомства: очередь сигналов, SLA, подтверждение и смена статуса. */
export function ConsolePage() {
  const { user } = useAuth();
  const [incidents, setIncidents] = useState<IncidentFeature[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [dispatches, setDispatches] = useState<Dispatch[]>([]);
  const [stats, setStats] = useState<AgencyStats | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [showClosed, setShowClosed] = useState(false);
  const [now, setNow] = useState(Date.now());
  const [tab, setTab] = useState<"signals" | "alerts">("signals");
  const [alerts, setAlerts] = useState<AgencyAlert[] | null>(null);
  const [composing, setComposing] = useState(false);

  const load = async () => {
    const [inc, disp, st, al] = await Promise.all([
      api.GET("/api/v1/agency/incidents/", { params: { query: showClosed ? {} : { status: ACTIVE_STATUSES } } as never }),
      api.GET("/api/v1/agency/dispatches/"),
      api.GET("/api/v1/agency/stats/"),
      api.GET("/api/v1/agency/alerts/"),
    ]);
    if (al.data) setAlerts(al.data);
    if (inc.data) {
      setIncidents((inc.data as unknown as FeatureCollection).features);
      setLoaded(true);
    }
    if (disp.data) setDispatches(disp.data);
    if (st.data) setStats(st.data as unknown as AgencyStats);
  };
  usePolling(load, 5_000, [showClosed]);
  usePolling(() => setNow(Date.now()), 1_000);

  // Сигнал моей службы по каждому инциденту (для SLA)
  const myDispatch = useMemo(() => {
    const map = new Map<string, Dispatch>();
    for (const d of dispatches) {
      if (user?.agency && d.agency?.id !== user.agency) continue;
      if (!map.has(d.incident)) map.set(d.incident, d);
    }
    return map;
  }, [dispatches, user?.agency]);

  const sources = useMemo<TextSource[]>(
    () => [
      ...(alerts ?? []).map((a) => ({ kind: "alert" as const, id: a.id, texts: { headline: a.headline, description: a.description ?? "" } })),
      ...incidents.map((f) => ({ kind: "incident" as const, id: f.id, texts: { title: f.properties.title, description: f.properties.description } })),
    ],
    [alerts, incidents],
  );
  useAutoTranslate(sources);
  const tr = useTr();

  const selected = incidents.find((f) => f.id === selectedId) ?? null;
  // SOS всегда наверху, остальное — в порядке сервера (свежие первыми)
  const queue = [...incidents].sort((a, b) => Number(isOpenSos(b)) - Number(isOpenSos(a)));

  const act = async (id: string, action: "ack" | string) => {
    if (action === "ack") {
      await api.POST("/api/v1/agency/incidents/{id}/ack/", { params: { path: { id } } });
    } else {
      await api.POST("/api/v1/agency/incidents/{id}/status/", {
        params: { path: { id } },
        body: { status: action } as never,
      });
    }
    await load();
  };

  return (
    <div className="layout">
      <SidebarDrawer label={loaded ? t("Очередь · {n}", { n: incidents.length }) : t("Очередь")}>
        {stats && (
          <dl className="stats">
            <Stat label={t("Новые")} value={stats.new} />
            <Stat label={t("В работе")} value={stats.in_progress} />
            <Stat label={t("Закрыто")} value={stats.resolved} />
            <Stat label={t("Просрочено")} value={stats.overdue} danger={stats.overdue > 0} />
          </dl>
        )}

        <div className="tabs" role="group">
          <button aria-pressed={tab === "signals"} onClick={() => setTab("signals")}>
            {t("Сигналы")}
          </button>
          <button aria-pressed={tab === "alerts"} onClick={() => setTab("alerts")}>
            {t("Объявления")}
          </button>
        </div>

        {tab === "alerts" && (
          <AlertList alerts={alerts ?? []} loaded={alerts !== null} onChanged={load} onNew={() => setComposing(true)} />
        )}

        <section hidden={tab !== "signals"}>
          <div className="row between">
            <h2>{loaded ? t("Очередь: {n}", { n: incidents.length }) : t("Загружаем очередь…")}</h2>
            <label className="hint">
              <input type="checkbox" checked={showClosed} onChange={(e) => setShowClosed(e.target.checked)} /> {t("показать закрытые")}
            </label>
          </div>
          {loaded && incidents.length === 0 && <p className="hint">{t("Новых сигналов нет.")}</p>}
          <ul className="list">
            {queue.map((f) => {
              const d = myDispatch.get(f.id);
              return (
                <li key={f.id} className={[f.id === selectedId && "selected", isOpenSos(f) && "urgent"].filter(Boolean).join(" ")}>
                  <button onClick={() => setSelectedId(f.id)}>
                    {d && <Sla dispatch={d} now={now} />}
                    <CategoryBadge category={f.properties.category} />
                    <span className="grow">
                      <strong>{tr(f.properties.title) || categoryName(f.properties)}</strong>
                      <span className="meta">
                        <span>{statusName(f.properties)}</span>
                        <span>{timeAgo(f.properties.occurred_at)}</span>
                      </span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </section>
      </SidebarDrawer>

      <div className="stage">
        <IncidentMap
          incidents={incidents}
          alerts={(alerts ?? []).map((a) => ({ id: a.id, rings: alertRings(a.area) }))}
          selectedId={selectedId}
          onSelect={setSelectedId}
        />

        {composing && (
          <AlertForm
            onDone={() => {
              setComposing(false);
              void load();
            }}
            onCancel={() => setComposing(false)}
          />
        )}

        {selected && !composing && (
          <section className="sheet">
            <div className="row between">
              <h2 className="grow">{tr(selected.properties.title) || categoryName(selected.properties)}</h2>
              <button onClick={() => setSelectedId(null)}>{t("Свернуть")}</button>
            </div>
            <p>{tr(selected.properties.description) || t("Без описания")}</p>
            <TranslationNote texts={[selected.properties.title, selected.properties.description]} />
            <Photos key={selected.id} incidentId={selected.id} version={selected.properties.updated_at} />
            <div className="meta">
              <span>{categoryName(selected.properties)}</span>
              <span>{statusName(selected.properties)}</span>
              <span>{t("Сообщений: {n}", { n: selected.properties.report_count })}</span>
              <span>{t("Уверенность: {n}%", { n: Math.round(selected.properties.confidence * 100) })}</span>
              <span>
                {t("Точное место: {place}", {
                  place: `${selected.geometry.coordinates[1].toFixed(5)}, ${selected.geometry.coordinates[0].toFixed(5)}`,
                })}
              </span>
            </div>
            <div className="row">
              {!myDispatch.get(selected.id)?.ack_at && (
                <button className="primary" onClick={() => act(selected.id, "ack")}>
                  {t("Принять сигнал")}
                </button>
              )}
              {STATUS_ACTIONS.map(([status, label]) => (
                <button key={status} disabled={selected.properties.status === status} onClick={() => act(selected.id, status)}>
                  {t(label)}
                </button>
              ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

/** Фото из сообщений. <img> не умеет слать токен, поэтому качаем сами. */
function Photos({ incidentId, version }: { incidentId: string; version: string }) {
  const [urls, setUrls] = useState<string[]>([]);

  useEffect(() => {
    let cancelled = false;
    const created: string[] = [];
    void (async () => {
      const list = await api.GET("/api/v1/agency/incidents/{id}/photos/", { params: { path: { id: incidentId } } });
      if (!list.data) return;
      for (const photo of list.data) {
        const file = await api.GET("/api/v1/agency/incidents/{id}/photos/{photo_id}/", {
          params: { path: { id: incidentId, photo_id: photo.id } },
          parseAs: "blob",
        });
        if (cancelled) return;
        if (file.data) created.push(URL.createObjectURL(file.data as unknown as Blob));
      }
      if (!cancelled) setUrls([...created]);
    })();
    return () => {
      cancelled = true;
      created.forEach((url) => URL.revokeObjectURL(url));
    };
  }, [incidentId, version]);

  if (urls.length === 0) return null;
  return (
    <div className="photos">
      {urls.map((url, i) => (
        <a key={url} href={url} target="_blank" rel="noreferrer">
          <img src={url} alt={t("Фото {n}", { n: i + 1 })} />
        </a>
      ))}
    </div>
  );
}

function Stat({ label, value, danger }: { label: string; value: number; danger?: boolean }) {
  return (
    <div className={danger ? "danger" : ""}>
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

function Sla({ dispatch, now }: { dispatch: Dispatch; now: number }) {
  if (dispatch.ack_at) return <span className="timer done">{t("принят")}</span>;
  if (dispatch.closed_at) return <span className="timer done">{t("закрыт")}</span>;
  if (!dispatch.sla_deadline) return null;
  const left = Math.round((new Date(dispatch.sla_deadline).getTime() - now) / 1000);
  return (
    <span className={left < 0 ? "timer late" : "timer wait"}>
      {formatDuration(Math.abs(left))}
      <small>{left < 0 ? t("просрочен") : t("осталось")}</small>
    </span>
  );
}
