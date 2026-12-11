import "@fontsource-variable/host-grotesk";
import "../landing.css";

import type { ReactNode } from "react";

import { isOperator, useAuth } from "../auth";
import { Settings } from "../components/Settings";
import { t, type TextKey } from "../i18n";
import { CATEGORY_COLORS, EMERGENCY_NUMBERS } from "../labels";

interface Props {
  onMap: () => void;
  onLogin: () => void;
  onConsole: () => void;
}

const SECTIONS: [string, TextKey][] = [
  ["what", "Что это"],
  ["how", "Что умеет"],
  ["faq", "Вопросы"],
];

const FACTS: [TextKey, TextKey][] = [
  ["2 с", "удерживать SOS, чтобы сигнал не ушёл случайно"],
  ["100 м", "шаг сетки: точный адрес на общей карте не виден"],
  ["3", "языка: кыргызский, русский, английский"],
];

const FAQ: [TextKey, TextKey][] = [
  ["Это замена 112?", "Нет. Jardam не связан с 112. Если опасно сейчас, сначала позвоните."],
  ["Нужен ли аккаунт?", "Карту видно без входа. Чтобы сообщить о происшествии или отправить SOS, нужно войти."],
  ["Кто видит, где я?", "Службы видят точное место. На общей карте точка показана примерно."],
  ["Всё ли видно на общей карте?", "Нет. SOS и насильственные преступления жителям не показываются, закрытые события с карты убираются."],
  ["Приедет ли наряд сам?", "Нет. Сигнал попадает в очередь к оператору, и решает человек."],
  ["Это уже настоящая служба?", "Пока это демонстрационный проект: не рассчитывайте на него в настоящей беде."],
];

/** Всегда файл из последнего релиза: имя `jardam.apk` в релизах не менять. */
const APK_URL = "https://github.com/OlanandaYT-commits/jardam/releases/latest/download/jardam.apk";

const scrollTo = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });

/** Страница о приложении: открывается первой, кнопки сверху ведут на карту. */
export function LandingPage({ onMap, onLogin, onConsole }: Props) {
  const { user, logout } = useAuth();

  return (
    <div className="landing">
      <p className="l-notice">
        {t("В опасности прямо сейчас?")} <a href="tel:112">{t("Позвонить 112")}</a>
      </p>

      <header className="l-bar">
        <strong className="l-brand">Jardam</strong>
        <nav className="l-links">
          {SECTIONS.map(([id, label]) => (
            <button key={id} className="l-link" onClick={() => scrollTo(id)}>
              {t(label)}
            </button>
          ))}
        </nav>
        <div className="l-actions">
          <Settings />
          {isOperator(user) && <button onClick={onConsole}>{t("Пульт")}</button>}
          {user ? <button onClick={logout}>{t("Выйти")}</button> : <button onClick={onLogin}>{t("Войти")}</button>}
          <button className="l-primary" onClick={onMap}>
            {t("Открыть карту")}
          </button>
        </div>
      </header>

      <main>
        <section className="l-hero" id="what">
          <h1>{t("Что случилось рядом и как позвать на помощь")}</h1>
          <p className="l-lead">
            {t("Jardam («жардам» — «помощь») — это сайт для Бишкека. Жители видят происшествия на карте, сообщают о новых и отправляют SOS, а службы принимают эти сигналы на своём пульте.")}
          </p>
          <div className="l-cta">
            <button className="l-primary" onClick={onMap}>
              {t("Открыть карту")}
            </button>
            <a className="button l-download" href={APK_URL}>
              {t("Скачать приложение")}
            </a>
            <button onClick={() => scrollTo("how")}>{t("Что умеет")}</button>
          </div>
          <p className="l-caption">{t("Приложение для Android. При установке телефон попросит разрешить файлы из браузера.")}</p>

          <Scene className="l-scene-hero">
            <div className="l-doc l-doc-list">
              <b className="l-doc-title">{t("Что происходит в Бишкеке")}</b>
              <Event category="fire" title="Пожар" note="Подтверждено" />
              <Event category="accident" title="ДТП" note="В работе" />
              <Event category="flood" title="Подтопление" note="Новое" />
            </div>
            <div className="l-pins">
              <i style={{ left: "18%", top: "58%", background: CATEGORY_COLORS.flood }} />
              <i style={{ left: "52%", top: "26%", background: CATEGORY_COLORS.fire }} />
              <i style={{ left: "66%", top: "64%", background: CATEGORY_COLORS.accident }} />
            </div>
            <div className="l-doc l-doc-sos">
              <span className="l-sos">SOS</span>
              <span>
                <b>{t("Сигнал принят")}</b>
                {t("Оператор видит ваш сигнал.")}
              </span>
            </div>
          </Scene>

          <p className="l-caption">{t("Экраны на этой странице — примеры, данные в них вымышленные.")}</p>
          <dl className="l-facts">
            {FACTS.map(([value, label]) => (
              <div key={value}>
                <dt>{t(value)}</dt>
                <dd>{t(label)}</dd>
              </div>
            ))}
          </dl>
        </section>

        <div className="l-rows" id="how">
          <Row
            title="Карта происшествий"
            text="Пожары, ДТП, подтопления и другие события, которые происходят сейчас, а также официальные предупреждения с зоной на карте."
            points={["Фильтр по категориям", "Смотреть можно без входа"]}
          >
            <div className="l-doc l-doc-alert">
              <b>{t("Сильный мороз")}</b>
              <div className="l-chips">
                {(
                  [
                    ["fire", "Пожар"],
                    ["flood", "Подтопление"],
                    ["accident", "ДТП"],
                    ["mudflow", "Сель или оползень"],
                  ] as [string, TextKey][]
                ).map(([category, label]) => (
                  <span key={category}>
                    <i style={{ background: CATEGORY_COLORS[category] }} />
                    {t(label)}
                  </span>
                ))}
              </div>
            </div>
          </Row>

          <Row
            title="Сообщить о происшествии"
            text="Отметьте место, выберите, что случилось, добавьте подробности и фото. Похожие сообщения рядом складываются в одно событие, а не в десяток точек."
            points={["Фото увидят только службы", "Рядом — это до 300 метров и в пределах 2 часов"]}
          >
            <div className="l-doc">
              <b className="l-doc-title">{t("Сообщить о происшествии")}</b>
              <span className="l-field">
                <small>{t("Что случилось")}</small>
                {t("Подтопление")}
              </span>
              <span className="l-field">
                <small>{t("Подробности")}</small>
                {t("Вода на дороге, не проехать")}
              </span>
              <span className="l-fake-button">{t("Отправить")}</span>
            </div>
          </Row>

          <Row
            title="SOS и пульт служб"
            text="Удерживайте SOS две секунды — службы получат сигнал с вашим местом. В пульте SOS стоит первым, у каждого сигнала идёт таймер, а оператор принимает его и ведёт до закрытия."
            points={["Вы видите, принят ли ваш сигнал", "Действия операторов записываются в журнал"]}
          >
            <div className="l-doc l-doc-dark">
              <b className="l-doc-title">{t("Пульт")}</b>
              <span className="l-queue">
                <time>4:12</time>
                <b>SOS</b>
                <span className="l-fake-button">{t("Принять сигнал")}</span>
              </span>
              <span className="l-queue">
                <time>8:40</time>
                <b>{t("ДТП")}</b>
                <small>{t("принят")}</small>
              </span>
            </div>
          </Row>
        </div>

        <section className="l-faq" id="faq">
          <h2>{t("Вопросы")}</h2>
          <dl>
            {FAQ.map(([question, answer]) => (
              <div key={question}>
                <dt>{t(question)}</dt>
                <dd>{t(answer)}</dd>
              </div>
            ))}
          </dl>
        </section>
      </main>

      <footer className="l-foot">
        <div className="l-foot-top">
          <button className="l-primary" onClick={onMap}>
            {t("Открыть карту")}
          </button>
          <nav aria-label={t("Экстренные телефоны")}>
            {EMERGENCY_NUMBERS.map(([number, label]) => (
              <a key={number} href={`tel:${number}`}>
                <b>{number}</b> {t(label)}
              </a>
            ))}
          </nav>
        </div>
        <span className="l-wordmark" aria-hidden="true">
          Jardam
        </span>
      </footer>
    </div>
  );
}

/** «Стол» с бумажной картой, на котором лежат экраны. Только картинка: читалки её пропускают. */
function Scene({ className = "", children }: { className?: string; children: ReactNode }) {
  return (
    <div className={`l-scene ${className}`} aria-hidden="true">
      {children}
    </div>
  );
}

function Event({ category, title, note }: { category: string; title: TextKey; note: TextKey }) {
  return (
    <span className="l-event">
      <i style={{ background: CATEGORY_COLORS[category] }} />
      <span>
        <b>{t(title)}</b>
        <small>{t(note)}</small>
      </span>
    </span>
  );
}

function Row({ title, text, points, children }: { title: TextKey; text: TextKey; points: TextKey[]; children: ReactNode }) {
  return (
    <section className="l-row">
      <div className="l-row-text">
        <h2>{t(title)}</h2>
        <p>{t(text)}</p>
        <ul>
          {points.map((point) => (
            <li key={point}>{t(point)}</li>
          ))}
        </ul>
      </div>
      <Scene>{children}</Scene>
    </section>
  );
}
