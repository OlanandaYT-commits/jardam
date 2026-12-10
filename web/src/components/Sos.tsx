import { useEffect, useRef, useState } from "react";

import { api } from "../api/client";
import type { components } from "../api/schema";
import { usePolling } from "../usePolling";

type Signal = components["schemas"]["SOSStatus"];

const HOLD_MS = 2000;
const DISMISSED = "jardam.sos.dismissed";

/** Что пошло не так; "login" — сигнал без входа отправить нельзя. */
export type SosProblem = "login" | "location" | "send" | "limit" | "nobody";

/** Отправка SOS и слежение за тем, что с ним стало. Наряд никто не отправляет сам: ждём оператора. */
export function useSos(userId: number | string | null) {
  const [signal, setSignal] = useState<Signal | null>(null);
  const [step, setStep] = useState<"locating" | "sending" | null>(null);
  const [problem, setProblem] = useState<SosProblem | null>(null);
  const [dismissed, setDismissed] = useState(() => localStorage.getItem(DISMISSED));
  const attempt = useRef(0); // ответ геолокации после отмены не должен ничего отправить

  const refresh = async () => {
    if (!userId) return setSignal(null);
    try {
      const { data } = await api.GET("/api/v1/sos/mine/");
      if (data) setSignal(data.signal);
    } catch {
      // нет связи: оставляем последнее известное состояние
    }
  };
  usePolling(() => void refresh(), 5_000, [userId]);

  const send = async (lat: number, lon: number, accuracy?: number) => {
    attempt.current += 1;
    setProblem(null);
    setStep("sending");
    try {
      const { data, response } = await api.POST("/api/v1/sos/", {
        body: { lat, lon, silent: false, device_info: accuracy ? { accuracy_m: accuracy } : {} },
      });
      if (!response.ok) {
        setProblem(response.status === 429 ? "limit" : response.status === 401 ? "login" : "send");
      } else {
        const sent = data as unknown as { dispatches: unknown[] };
        if (sent.dispatches.length === 0) setProblem("nobody");
        await refresh();
      }
    } catch {
      setProblem("send");
    }
    setStep(null);
  };

  const start = () => {
    if (!userId) return setProblem("login");
    if (!navigator.geolocation) return setProblem("location");
    const current = ++attempt.current;
    setProblem(null);
    setStep("locating");
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        if (current === attempt.current) void send(coords.latitude, coords.longitude, coords.accuracy);
      },
      () => {
        if (current !== attempt.current) return;
        setStep(null);
        setProblem("location");
      },
      { enableHighAccuracy: true, timeout: 10_000, maximumAge: 30_000 },
    );
  };

  const cancel = () => {
    attempt.current += 1;
    setStep(null);
    setProblem(null);
  };

  const dismiss = () => {
    if (!signal) return;
    localStorage.setItem(DISMISSED, signal.incident_id);
    setDismissed(signal.incident_id);
  };

  const visible = signal && !(signal.state === "closed" && signal.incident_id === dismissed) ? signal : null;
  const active = visible !== null && visible.state !== "closed";

  return { signal: visible, active, step, problem, start, send, cancel, dismiss };
}

/** Срабатывает только после удержания, чтобы не отправить сигнал случайно. */
export function SosButton({ onFire }: { onFire: () => void }) {
  const [holding, setHolding] = useState(false);
  const timer = useRef<number | undefined>(undefined);

  const release = () => {
    window.clearTimeout(timer.current);
    timer.current = undefined;
    setHolding(false);
  };
  const press = () => {
    if (timer.current !== undefined) return;
    setHolding(true);
    timer.current = window.setTimeout(() => {
      release();
      onFire();
    }, HOLD_MS);
  };
  useEffect(() => () => window.clearTimeout(timer.current), []);

  return (
    <button
      className={holding ? "sos holding" : "sos"}
      aria-label="SOS: удерживайте две секунды, чтобы отправить сигнал службам"
      onPointerDown={(e) => e.button === 0 && press()}
      onPointerUp={release}
      onPointerLeave={release}
      onPointerCancel={release}
      onKeyDown={(e) => (e.key === " " || e.key === "Enter") && !e.repeat && press()}
      onKeyUp={release}
      onBlur={release}
      onContextMenu={(e) => e.preventDefault()}
    >
      SOS
      <small>{holding ? "держите" : "держать 2 с"}</small>
    </button>
  );
}

const PROBLEMS: Record<SosProblem, [string, string]> = {
  login: ["Нужно войти", "Без входа сигнал с сайта не отправить."],
  location: ["Не получилось узнать, где вы", "Разрешите доступ к геолокации или отметьте место сами."],
  send: ["Сигнал не отправлен", "Нет связи или ошибка сервера."],
  limit: ["Слишком много сигналов подряд", "Подождите минуту."],
  nobody: ["Сигнал записан, но служб рядом нет", "Ни одна служба не подключена."],
};

function signalText(signal: Signal): [string, string] {
  if (signal.state === "sent") return ["Сигнал отправлен", "Ждём, пока оператор его примет."];
  if (signal.state === "accepted") {
    return ["Сигнал принят", signal.accepted_by ? `${signal.accepted_by}: оператор видит ваш сигнал.` : "Оператор видит ваш сигнал."];
  }
  if (signal.state === "in_progress") return ["Службы работают по вашему сигналу", signal.accepted_by ?? ""];
  return ["Вызов закрыт", "Если помощь ещё нужна, звоните 112 или отправьте SOS снова."];
}

export function SosCard({
  sos,
  onPickOnMap,
  onLogin,
}: {
  sos: ReturnType<typeof useSos>;
  onPickOnMap: () => void;
  onLogin: () => void;
}) {
  const { signal, step, problem } = sos;
  if (!signal && !step && !problem) return null;

  const [title, text] = step
    ? step === "locating"
      ? ["Определяем, где вы…", "Разрешите доступ к геолокации, если браузер спросит."]
      : ["Отправляем сигнал…", ""]
    : problem
      ? PROBLEMS[problem]
      : signalText(signal!);
  const tone = problem ? "bad" : !step && signal && (signal.state === "accepted" || signal.state === "in_progress") ? "good" : "wait";
  const closed = !step && !problem && signal?.state === "closed";

  return (
    <section className={`sos-card ${tone}`} role="status">
      <h2>{title}</h2>
      {text && <p>{text}</p>}
      <div className="row">
        {!closed && (
          <a className="button primary" href="tel:112">
            Позвонить 112
          </a>
        )}
        {(problem === "location" || step === "locating") && <button onClick={onPickOnMap}>Отметить на карте</button>}
        {problem === "login" && <button onClick={onLogin}>Войти</button>}
        {(problem || step === "locating") && <button onClick={sos.cancel}>{problem ? "Закрыть" : "Отмена"}</button>}
        {closed && <button onClick={sos.dismiss}>Понятно</button>}
      </div>
    </section>
  );
}
