import { useSyncExternalStore } from "react";

/** Русский текст — это ключ. Для каждого ключа: [кыргызча, english]. Пропустить перевод не даст проверка типов. */
const TEXTS = {
  "Jardam — карта ЧС": ["Jardam — ӨК картасы", "Jardam — emergency map"],
  "Язык": ["Тил", "Language"],
  "Загрузка…": ["Жүктөлүүдө…", "Loading…"],
  "Карта": ["Карта", "Map"],
  "Пульт": ["Пульт", "Console"],
  "Выйти": ["Чыгуу", "Sign out"],
  "Войти": ["Кирүү", "Sign in"],
  "Житель": ["Жашоочу", "Resident"],
  "Служба": ["Кызмат", "Service"],
  "Администратор": ["Администратор", "Administrator"],

  "Вход": ["Кирүү", "Sign in"],
  "Регистрация жителя": ["Жашоочуну каттоо", "Resident sign-up"],
  "Телефон": ["Телефон", "Phone"],
  "Телефон или логин": ["Телефон же логин", "Phone or username"],
  "Имя (необязательно)": ["Аты (милдеттүү эмес)", "Name (optional)"],
  "Пароль": ["Сырсөз", "Password"],
  "Не короче 8 символов и не только цифры.": ["Кеминде 8 белги, жалаң сан болбосун.", "At least 8 characters, not only digits."],
  "Зарегистрироваться": ["Катталуу", "Sign up"],
  "У меня уже есть аккаунт": ["Менде аккаунт бар", "I already have an account"],
  "Первый раз? Регистрация": ["Биринчи жолубу? Катталуу", "First time? Sign up"],
  "Аккаунты служб выдаёт администратор.": ["Кызматтардын аккаунтун администратор берет.", "Service accounts are issued by an administrator."],
  "Демо: citizen, police, fire, ambulance, admin. Пароль 0000.": [
    "Демо: citizen, police, fire, ambulance, admin. Сырсөз 0000.",
    "Demo: citizen, police, fire, ambulance, admin. Password 0000.",
  ],
  "Неверный телефон или пароль": ["Телефон же сырсөз туура эмес", "Wrong phone or password"],
  "Не удалось войти": ["Кирүү мүмкүн болгон жок", "Could not sign in"],
  "Не удалось зарегистрироваться": ["Катталуу мүмкүн болгон жок", "Could not sign up"],

  "Пожар": ["Өрт", "Fire"],
  "Подтопление": ["Суу каптоо", "Flooding"],
  "ДТП": ["Жол кырсыгы", "Road accident"],
  "Ураган": ["Бороон", "Storm"],
  "Медицина": ["Медицина", "Medical"],
  "Насильственное преступление": ["Зомбулук кылмышы", "Violent crime"],
  "Имущественное преступление": ["Мүлккө каршы кылмыш", "Property crime"],
  "SOS": ["SOS", "SOS"],
  "Другое": ["Башка", "Other"],

  "Новое": ["Жаңы", "New"],
  "Подтверждено": ["Ырасталды", "Confirmed"],
  "В работе": ["Иштелүүдө", "In progress"],
  "Закрыто": ["Жабылды", "Closed"],
  "Ложный вызов": ["Жалган чакыруу", "False alarm"],

  "Экстренные телефоны": ["Шашылыш телефондор", "Emergency numbers"],
  "пожарные": ["өрт өчүрүү", "fire"],
  "милиция": ["милиция", "police"],
  "скорая": ["тез жардам", "ambulance"],
  "спасатели": ["куткаруучулар", "rescue"],

  "Что происходит в Бишкеке": ["Бишкекте эмне болуп жатат", "What is happening in Bishkek"],
  "Точки показаны примерно: точный адрес видят только службы.": [
    "Чекиттер болжол менен көрсөтүлгөн: так даректи кызматтар гана көрөт.",
    "Points are approximate: only services see the exact address.",
  ],
  "Показать категории": ["Категорияларды көрсөтүү", "Show categories"],
  "События на карте: {n}": ["Картадагы окуялар: {n}", "Events on the map: {n}"],
  "Загружаем события…": ["Окуялар жүктөлүүдө…", "Loading events…"],
  "Здесь тихо. Отодвиньте карту или снимите фильтр.": [
    "Бул жерде тынч. Картаны жылдырыңыз же чыпканы алыңыз.",
    "Nothing here. Move the map or clear the filter.",
  ],
  "Нажмите на карту, где вы": ["Кайда экениңизди картадан басыңыз", "Tap the map where you are"],
  "Нажмите на карту, где это случилось": ["Окуя болгон жерди картадан басыңыз", "Tap the map where it happened"],
  "Отмена": ["Жокко чыгаруу", "Cancel"],
  "Сообщить о происшествии": ["Окуя тууралуу кабарлоо", "Report an incident"],
  "Войти и сообщить": ["Кирип, кабарлоо", "Sign in to report"],
  "{time} · сообщений: {n}": ["{time} · билдирүүлөр: {n}", "{time} · reports: {n}"],

  "Место: {place}": ["Орду: {place}", "Location: {place}"],
  "Что случилось": ["Эмне болду", "What happened"],
  "Подробности": ["Толук маалымат", "Details"],
  "Фото (по желанию)": ["Сүрөт (каалоо боюнча)", "Photo (optional)"],
  "Выбранное фото": ["Тандалган сүрөт", "Selected photo"],
  "Фото увидят только службы.": ["Сүрөттү кызматтар гана көрөт.", "Only services will see the photo."],
  "Отправить": ["Жөнөтүү", "Send"],
  "Спасибо! Сообщение передано службам.": ["Рахмат! Билдирүү кызматтарга берилди.", "Thank you! Your report was passed to the services."],
  "Не удалось отправить сообщение": ["Билдирүү жөнөтүлгөн жок", "Could not send the report"],
  "Не удалось отправить сообщение. Проверьте связь": [
    "Билдирүү жөнөтүлгөн жок. Байланышты текшериңиз",
    "Could not send the report. Check your connection",
  ],

  "Новые": ["Жаңылар", "New"],
  "Просрочено": ["Мөөнөтү өткөн", "Overdue"],
  "Очередь: {n}": ["Кезек: {n}", "Queue: {n}"],
  "Загружаем очередь…": ["Кезек жүктөлүүдө…", "Loading the queue…"],
  "показать закрытые": ["жабылгандарды көрсөтүү", "show closed"],
  "Новых сигналов нет.": ["Жаңы сигнал жок.", "No new signals."],
  "Свернуть": ["Жыйноо", "Collapse"],
  "Без описания": ["Сүрөттөмөсү жок", "No description"],
  "Сообщений: {n}": ["Билдирүүлөр: {n}", "Reports: {n}"],
  "Уверенность: {n}%": ["Ишенимдүүлүк: {n}%", "Confidence: {n}%"],
  "Точное место: {place}": ["Так орду: {place}", "Exact location: {place}"],
  "Принять сигнал": ["Сигналды кабыл алуу", "Accept signal"],
  "В работу": ["Ишке алуу", "Start work"],
  "Закрыть": ["Жабуу", "Close"],
  "Фото {n}": ["Сүрөт {n}", "Photo {n}"],
  "принят": ["кабыл алынды", "accepted"],
  "закрыт": ["жабылды", "closed"],
  "просрочен": ["кечикти", "overdue"],
  "осталось": ["калды", "left"],

  "только что": ["азыр эле", "just now"],
  "{n} мин назад": ["{n} мүн мурун", "{n} min ago"],
  "{n} ч назад": ["{n} саат мурун", "{n} h ago"],
  "{n} ч": ["{n} саат", "{n} h"],

  "Нужно войти": ["Кирүү керек", "Sign in first"],
  "Без входа сигнал с сайта не отправить.": ["Кирбей туруп сайттан сигнал жөнөтүлбөйт.", "The site cannot send a signal until you sign in."],
  "Не получилось узнать, где вы": ["Кайда экениңизди аныктай алган жокпуз", "We could not find your location"],
  "Разрешите доступ к геолокации или отметьте место сами.": [
    "Геолокацияга уруксат бериңиз же жерди өзүңүз белгилеңиз.",
    "Allow location access or mark the place yourself.",
  ],
  "Сигнал не отправлен": ["Сигнал жөнөтүлгөн жок", "Signal not sent"],
  "Нет связи или ошибка сервера.": ["Байланыш жок же серверде ката.", "No connection or a server error."],
  "Слишком много сигналов подряд": ["Катары менен өтө көп сигнал", "Too many signals in a row"],
  "Подождите минуту.": ["Бир мүнөт күтүңүз.", "Wait a minute."],
  "Сигнал записан, но служб рядом нет": ["Сигнал жазылды, бирок жакын жерде кызмат жок", "Signal saved, but no service is nearby"],
  "Ни одна служба не подключена.": ["Бир да кызмат туташкан эмес.", "No service is connected."],
  "Сигнал отправлен": ["Сигнал жөнөтүлдү", "Signal sent"],
  "Ждём, пока оператор его примет.": ["Оператор кабыл алганын күтүп жатабыз.", "Waiting for an operator to accept it."],
  "Сигнал принят": ["Сигнал кабыл алынды", "Signal accepted"],
  "{name}: оператор видит ваш сигнал.": ["{name}: оператор сигналыңызды көрүп турат.", "{name}: an operator sees your signal."],
  "Оператор видит ваш сигнал.": ["Оператор сигналыңызды көрүп турат.", "An operator sees your signal."],
  "Службы работают по вашему сигналу": ["Кызматтар сигналыңыз боюнча иштеп жатат", "Services are working on your signal"],
  "Вызов закрыт": ["Чакыруу жабылды", "Call closed"],
  "Если помощь ещё нужна, звоните 112 или отправьте SOS снова.": [
    "Жардам дагы керек болсо, 112ге чалыңыз же SOSту кайра жөнөтүңүз.",
    "If you still need help, call 112 or send SOS again.",
  ],
  "SOS: удерживайте две секунды, чтобы отправить сигнал службам": [
    "SOS: кызматтарга сигнал жөнөтүү үчүн эки секунд басып туруңуз",
    "SOS: hold for two seconds to alert the services",
  ],
  "держите": ["кармаңыз", "hold"],
  "держать 2 с": ["2 с басуу", "hold 2 s"],
  "Определяем, где вы…": ["Кайда экениңиз аныкталууда…", "Finding your location…"],
  "Разрешите доступ к геолокации, если браузер спросит.": [
    "Браузер сураса, геолокацияга уруксат бериңиз.",
    "Allow location access if the browser asks.",
  ],
  "Отправляем сигнал…": ["Сигнал жөнөтүлүүдө…", "Sending the signal…"],
  "Позвонить 112": ["112ге чалуу", "Call 112"],
  "Отметить на карте": ["Картадан белгилөө", "Mark on the map"],
  "Понятно": ["Түшүндүм", "Got it"],

  "Показать, где я": ["Кайда экенимди көрсөтүү", "Show where I am"],
  "Геолокация недоступна": ["Геолокация жеткиликсиз", "Location unavailable"],
  "точность ±{n} м": ["тактыгы ±{n} м", "accuracy ±{n} m"],
  "ищем вас…": ["издеп жатабыз…", "locating…"],
} satisfies Record<string, [string, string]>;

export type TextKey = keyof typeof TEXTS;
export type Lang = "ky" | "ru" | "en";

export const LANGS: [Lang, string][] = [
  ["ky", "Кыр"],
  ["ru", "Рус"],
  ["en", "Eng"],
];

const STORAGE = "jardam.lang";
const isLang = (value: unknown): value is Lang => LANGS.some(([code]) => code === value);

/** Выбранный раньше, иначе язык браузера, иначе русский. */
function initialLang(): Lang {
  const saved = localStorage.getItem(STORAGE);
  if (isLang(saved)) return saved;
  const browser = navigator.language.slice(0, 2);
  return isLang(browser) ? browser : "ru";
}

let lang = initialLang();
const listeners = new Set<() => void>();

function apply() {
  document.documentElement.lang = lang;
  document.title = t("Jardam — карта ЧС");
}

export function t(key: TextKey, params: Record<string, string | number> = {}): string {
  const text: string = lang === "ru" ? key : TEXTS[key][lang === "ky" ? 0 : 1];
  return text.replace(/\{(\w+)\}/g, (match, name: string) => String(params[name] ?? match));
}

export const dateLocale = () => (lang === "en" ? "en-GB" : "ru-RU");

export function setLang(next: Lang) {
  lang = next;
  localStorage.setItem(STORAGE, next);
  apply();
  listeners.forEach((notify) => notify());
}

/** Вызывается в корне приложения: смена языка перерисовывает всё дерево. */
export function useLang(): Lang {
  return useSyncExternalStore(
    (notify) => {
      listeners.add(notify);
      return () => listeners.delete(notify);
    },
    () => lang,
  );
}

apply();
