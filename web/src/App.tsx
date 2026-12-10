import { useState } from "react";

import { isOperator, useAuth } from "./auth";
import { ConsolePage } from "./pages/ConsolePage";
import { LoginPage } from "./pages/LoginPage";
import { MapPage } from "./pages/MapPage";

type Page = "map" | "console" | "login";

export function App() {
  const { user, loading, logout } = useAuth();
  const [page, setPage] = useState<Page>("map");

  if (loading) return <div className="center">Загрузка…</div>;

  const current = page === "console" && !isOperator(user) ? "map" : page;

  return (
    <div className="app">
      <header>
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
        {user ? (
          <>
            <span className="hint">
              {user.agency_name || user.username} · {user.role}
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
        {current === "map" && <MapPage />}
        {current === "console" && <ConsolePage />}
      </main>
    </div>
  );
}
