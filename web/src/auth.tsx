import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

import { api, tokens } from "./api/client";
import type { components } from "./api/schema";

type User = components["schemas"]["User"];

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (phone: string, code: string) => Promise<string | null>;
  logout: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!tokens.access) {
      setLoading(false);
      return;
    }
    api
      .GET("/api/v1/auth/me/")
      .then(({ data }) => setUser(data ?? null))
      .finally(() => setLoading(false));
  }, []);

  const login = useCallback(async (phone: string, code: string) => {
    const { data, response } = await api.POST("/api/v1/auth/login/", { body: { phone, code } });
    if (!response.ok || !data) {
      return response.status === 401 ? "Неверный телефон или код" : "Не удалось войти";
    }
    const payload = data as unknown as { user: User; access: string; refresh: string };
    tokens.set(payload.access, payload.refresh);
    setUser(payload.user);
    return null;
  }, []);

  const logout = useCallback(() => {
    tokens.clear();
    setUser(null);
  }, []);

  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth вне AuthProvider");
  return ctx;
}

export const isOperator = (user: User | null) => user?.role === "agency" || user?.role === "admin";
