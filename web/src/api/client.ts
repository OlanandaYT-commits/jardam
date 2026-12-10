import createClient, { type Middleware } from "openapi-fetch";

import type { paths } from "./schema";

const BASE_URL = import.meta.env.VITE_API_URL || "";
const ACCESS = "jardam.access";
const REFRESH = "jardam.refresh";

export const tokens = {
  get access() {
    return localStorage.getItem(ACCESS);
  },
  get refresh() {
    return localStorage.getItem(REFRESH);
  },
  set(access: string, refresh?: string) {
    localStorage.setItem(ACCESS, access);
    if (refresh) localStorage.setItem(REFRESH, refresh);
  },
  clear() {
    localStorage.removeItem(ACCESS);
    localStorage.removeItem(REFRESH);
  },
};

/** Обновить access по refresh. true, если получилось. */
async function refreshAccess(): Promise<boolean> {
  const refresh = tokens.refresh;
  if (!refresh) return false;
  const response = await fetch(`${BASE_URL}/api/v1/auth/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });
  if (!response.ok) {
    tokens.clear();
    return false;
  }
  const data = (await response.json()) as { access: string };
  tokens.set(data.access);
  return true;
}

// Тело запроса можно прочитать один раз, поэтому для повтора держим копию
const copies = new WeakMap<Request, Request>();

const auth: Middleware = {
  onRequest({ request }) {
    const access = tokens.access;
    if (access) request.headers.set("Authorization", `Bearer ${access}`);
    copies.set(request, request.clone());
    return request;
  },
  async onResponse({ request, response }) {
    // Протух access: один раз обновляем и повторяем запрос
    if (response.status !== 401 || request.headers.get("X-Retried")) return response;
    if (!(await refreshAccess())) return response;
    const retry = copies.get(request) ?? request;
    retry.headers.set("Authorization", `Bearer ${tokens.access}`);
    retry.headers.set("X-Retried", "1");
    return fetch(retry);
  },
};

export const api = createClient<paths>({ baseUrl: BASE_URL });
api.use(auth);
