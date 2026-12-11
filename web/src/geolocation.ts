/** Насколько точного положения достаточно, чтобы не ждать дальше. */
const GOOD_ACCURACY_M = 30;
/** Сколько ждать уточнения после первого ответа: SOS не должен висеть долго. */
const SETTLE_MS = 6_000;

/**
 * Первый ответ браузера часто грубый (по сети, сотни метров), GPS уточняет его через несколько секунд.
 * Отдаёт самое точное из полученного. Возвращает функцию отмены.
 */
export function bestPosition(onDone: (coords: GeolocationCoordinates) => void, onError: () => void): () => void {
  let best: GeolocationCoordinates | null = null;
  let timer: number | undefined;
  let finished = false;

  const stop = () => {
    finished = true;
    navigator.geolocation.clearWatch(watch);
    window.clearTimeout(timer);
  };
  const done = () => {
    if (finished || !best) return;
    stop();
    onDone(best);
  };
  const watch = navigator.geolocation.watchPosition(
    ({ coords }) => {
      if (finished) return;
      if (!best || coords.accuracy < best.accuracy) best = coords;
      if (best.accuracy <= GOOD_ACCURACY_M) done();
      else timer ??= window.setTimeout(done, SETTLE_MS);
    },
    () => {
      if (finished || best) return; // уже есть что отправить — дождёмся таймера
      stop();
      onError();
    },
    { enableHighAccuracy: true, timeout: 10_000, maximumAge: 10_000 },
  );
  return stop;
}
