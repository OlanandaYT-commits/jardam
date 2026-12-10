import { useMemo, useState } from "react";

import { api } from "../api/client";
import type { components } from "../api/schema";
import type { AgencyStats, FeatureCollection, IncidentFeature } from "../api/types";
import { useAuth } from "../auth";
import { IncidentMap } from "../components/IncidentMap";
import { CATEGORY_COLORS, STATUS_ACTIONS, timeAgo } from "../labels";
import { usePolling } from "../usePolling";

type Dispatch = components["schemas"]["Dispatch"];

const ACTIVE = "new,verified,in_progress";

/** Пульт ведомства: очередь сигналов, SLA, подтверждение и смена статуса. */
export function ConsolePage() {
  const { user } = useAuth();
  const [incidents, setIncidents] = useState<IncidentFeature[]>([]);
  const [dispatches, setDispatches] = useState<Dispatch[]>([]);
  const [stats, setStats] = useState<AgencyStats | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [showClosed, setShowClosed] = useState(false);
  const [now, setNow] = useState(Date.now());

  const load = async () => {
    const [inc, disp, st] = await Promise.all([
      api.GET("/api/v1/agency/incidents/", { params: { query: showClosed ? {} : { status: ACTIVE } } as never }),
      api.GET("/api/v1/agency/dispatches/"),
      api.GET("/api/v1/agency/stats/"),
    ]);
    if (inc.data) setIncidents((inc.data as unknown as FeatureCollection).features);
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

  const selected = incidents.find((f) => f.id === selectedId) ?? null;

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
      <aside className="sidebar">
        {stats && (
          <section className="stats">
            <Stat label="Новые" value={stats.new} />
            <Stat label="В работе" value={stats.in_progress} />
            <Stat label="Закрыто" value={stats.resolved} />
            <Stat label="Просрочено SLA" value={stats.overdue} danger={stats.overdue > 0} />
          </section>
        )}

        <section>
          <div className="row between">
            <h3>Очередь ({incidents.length})</h3>
            <label className="hint">
              <input type="checkbox" checked={showClosed} onChange={(e) => setShowClosed(e.target.checked)} /> закрытые
            </label>
          </div>
          <ul className="list">
            {incidents.map((f) => {
              const d = myDispatch.get(f.id);
              return (
                <li key={f.id} className={f.id === selectedId ? "selected" : ""} onClick={() => setSelectedId(f.id)}>
                  <span className="dot" style={{ background: CATEGORY_COLORS[f.properties.category] }} />
                  <div className="grow">
                    <strong>{f.properties.title || f.properties.category_label}</strong>
                    <small>
                      {f.properties.status_label} · {timeAgo(f.properties.occurred_at)}
                    </small>
                  </div>
                  {d && <Sla dispatch={d} now={now} />}
                </li>
              );
            })}
          </ul>
        </section>

        {selected && (
          <section className="card">
            <h3>{selected.properties.title || selected.properties.category_label}</h3>
            <p>{selected.properties.description || "Без описания"}</p>
            <small>
              {selected.properties.category_label} · {selected.properties.status_label} · сообщений:{" "}
              {selected.properties.report_count} · уверенность {Math.round(selected.properties.confidence * 100)}%
            </small>
            <small>
              {selected.geometry.coordinates[1].toFixed(5)}, {selected.geometry.coordinates[0].toFixed(5)} (точно)
            </small>
            <div className="row wrap">
              {!myDispatch.get(selected.id)?.ack_at && (
                <button className="primary" onClick={() => act(selected.id, "ack")}>
                  Принять сигнал
                </button>
              )}
              {STATUS_ACTIONS.map(([status, label]) => (
                <button key={status} disabled={selected.properties.status === status} onClick={() => act(selected.id, status)}>
                  {label}
                </button>
              ))}
            </div>
          </section>
        )}
      </aside>

      <IncidentMap incidents={incidents} selectedId={selectedId} onSelect={setSelectedId} />
    </div>
  );
}

function Stat({ label, value, danger }: { label: string; value: number; danger?: boolean }) {
  return (
    <div className={danger ? "stat danger" : "stat"}>
      <b>{value}</b>
      <span>{label}</span>
    </div>
  );
}

function Sla({ dispatch, now }: { dispatch: Dispatch; now: number }) {
  if (dispatch.ack_at) return <span className="badge ok">принят</span>;
  if (dispatch.closed_at) return <span className="badge">закрыт</span>;
  if (!dispatch.sla_deadline) return null;
  const left = Math.round((new Date(dispatch.sla_deadline).getTime() - now) / 1000);
  if (left < 0) return <span className="badge danger">просрочен {Math.abs(left)} с</span>;
  return <span className="badge warn">{left} с</span>;
}
