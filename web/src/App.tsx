import { useState } from "react";

import { isOperator, useAuth } from "./auth";
import { type Lang, LANGS, setLang, t, useLang } from "./i18n";
import { ROLE_LABELS } from "./labels";
import { ConsolePage } from "./pages/ConsolePage";
import { LoginPage } from "./pages/LoginPage";
import { MapPage } from "./pages/MapPage";

type Page = "map" | "console" | "login";

export function App() {
  const { user, loading, logout } = useAuth();
  const [page, setPage] = useState<Page>("map");
  const lang = useLang();

  if (loading) return <div className="center">{t("Загрузка…")}</div>;

  const current = page === "console" && !isOperator(user) ? "map" : page;

  return (
    <div className="app">
      <header className="topbar">
        <strong className="logo">Jardam</strong>
        <nav>
          <button className={current === "map" ? "active" : ""} onClick={() => setPage("map")}>
            {t("Карта")}
          </button>
          {isOperator(user) && (
            <button className={current === "console" ? "active" : ""} onClick={() => setPage("console")}>
              {t("Пульт")}
            </button>
          )}
        </nav>
        <div className="grow" />
        <select className="lang" aria-label={t("Язык")} value={lang} onChange={(e) => setLang(e.target.value as Lang)}>
          {LANGS.map(([code, name]) => (
            <option key={code} value={code}>
              {name}
            </option>
          ))}
        </select>
        {user ? (
          <>
            <span className="who">
              <b>{user.agency_name || user.first_name || user.username}</b>
              {ROLE_LABELS[user.role ?? ""] && t(ROLE_LABELS[user.role ?? ""])}
            </span>
            <button onClick={logout}>{t("Выйти")}</button>
          </>
        ) : (
          <button className="primary" onClick={() => setPage("login")}>
            {t("Войти")}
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
