import { useEffect, useState } from "react";

import { isOperator, useAuth } from "./auth";
import { ROLE_LABELS } from "./labels";
import { ConsolePage } from "./pages/ConsolePage";
import { LoginPage } from "./pages/LoginPage";
import { MapPage } from "./pages/MapPage";

type Page = "map" | "console" | "login";
type Theme = "light" | "dark";

const THEME_KEY = "jardam.theme";

export function App() {
  const { user, loading, logout } = useAuth();
  const [page, setPage] = useState<Page>("map");
  const [theme, setTheme] = useState<Theme>(() => (localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light"));

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem(THEME_KEY, theme);
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "dark" ? "#1f2126" : "#f3ede4");
  }, [theme]);

  if (loading) return <div className="center">Загрузка…</div>;

  const current = page === "console" && !isOperator(user) ? "map" : page;
  const nextTheme: Theme = theme === "light" ? "dark" : "light";

  return (
    <div className="app">
      <header className="topbar">
        <strong className="logo">Jardam</strong>
        <nav>
          <button className={current === "map" ? "active" : ""} onClick={() => setPage("map")}>
            Карта
          </button>
          {isOperator(user) && (
            <button className={current === "console" ? "active" : ""} onClick={() => setPage("console")}>
              Пульт
            </button>
          )}
        </nav>
        <div className="grow" />
        <button
          type="button"
          className="theme-toggle"
          onClick={() => setTheme(nextTheme)}
          aria-label={theme === "light" ? "Включить тёмную тему" : "Включить светлую тему"}
          title={theme === "light" ? "Включить тёмную тему" : "Включить светлую тему"}
        >
          {theme === "light" ? (
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z" />
            </svg>
          ) : (
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="4" />
              <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
            </svg>
          )}
          <span className="theme-label">{theme === "light" ? "Тёмная" : "Светлая"}</span>
        </button>
        {user ? (
          <>
            <span className="who">
              <b>{user.agency_name || user.first_name || user.username}</b>
              {ROLE_LABELS[user.role ?? ""]}
            </span>
            <button onClick={logout}>Выйти</button>
          </>
        ) : (
          <button className="primary" onClick={() => setPage("login")}>
            Войти
          </button>
        )}
      </header>
      <main>
        {current === "login" && !user && <LoginPage onDone={() => setPage("map")} />}
        {current === "map" && <MapPage onLogin={() => setPage("login")} />}
        {current === "console" && <ConsolePage />}
      </main>
    </div>
  );
}
