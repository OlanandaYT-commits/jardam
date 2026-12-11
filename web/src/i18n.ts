import { useSyncExternalStore } from "react";

/** Русский текст — это ключ. Для каждого ключа: [кыргызча, english]. Пропустить перевод не даст проверка типов. */
const TEXTS = {
  "Jardam — карта ЧС": ["Jardam — ӨК картасы", "Jardam — emergency map"],
  "Настройки": ["Жөндөөлөр", "Settings"],
  "Тема": ["Тема", "Theme"],
  "Светлая": ["Жарык", "Light"],
  "Тёмная": ["Караңгы", "Dark"],
  "Что происходит": ["Эмне болуп жатат", "What is happening"],
  "Что происходит · {n}": ["Эмне болуп жатат · {n}", "What is happening · {n}"],
  "Очередь": ["Кезек", "Queue"],
  "Очередь · {n}": ["Кезек · {n}", "Queue · {n}"],
  "Свернуть панель": ["Панелди жыйноо", "Collapse panel"],
  "Потяните вверх или нажмите, чтобы открыть список": [
    "Тизмени ачуу үчүн өйдө тартыңыз же басыңыз",
    "Drag up or tap to open the list",
  ],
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
  "{district}: событий — {n}": ["{district}: окуялар — {n}", "{district}: events — {n}"],
  "Только мой район: {district}": ["Менин районум гана: {district}", "My district only: {district}"],
  "Нажмите «Где я» на карте, чтобы видеть новости своего района.": [
    "Районуңуздун жаңылыктарын көрүү үчүн картадагы «Мен кайдамын» баскычын басыңыз.",
    "Tap “Where am I” on the map to see news for your district.",
  ],
  "Приблизить": ["Жакындатуу", "Zoom in"],
  "Отдалить": ["Алыстатуу", "Zoom out"],
  "Переведено · показать оригинал": ["Которулду · түп нускасын көрсөтүү", "Translated · show original"],
  "Показать перевод": ["Котормосун көрсөтүү", "Show translation"],
  "Вы вне районов Бишкека: новости по областям пока не подключены.": [
    "Сиз Бишкектин райондорунан тышкарысыз: облустар боюнча жаңылыктар азырынча кошула элек.",
    "You are outside Bishkek’s districts: regional news is not available yet.",
  ],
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
  "О приложении": ["Тиркеме жөнүндө", "About"],
  "В опасности прямо сейчас?": ["Азыр эле коркунучтасызбы?", "In danger right now?"],
  "Что это": ["Бул эмне", "What it is"],
  "Что умеет": ["Эмне кыла алат", "What it does"],
  "Вопросы": ["Суроолор", "Questions"],
  "Открыть карту": ["Картаны ачуу", "Open the map"],
  "Скачать приложение": ["Колдонмону жүктөп алуу", "Download the app"],
  "Приложение для Android. При установке телефон попросит разрешить файлы из браузера.": [
    "Android үчүн колдонмо. Орнотууда телефон браузерден келген файлдарга уруксат сурайт.",
    "Android app. When installing, the phone will ask to allow files from the browser.",
  ],
  "Что случилось рядом и как позвать на помощь": [
    "Жакын жерде эмне болду жана жардамга кантип чакыруу керек",
    "What happened nearby and how to call for help",
  ],
  "Jardam («жардам» — «помощь») — это сайт для Бишкека. Жители видят происшествия на карте, сообщают о новых и отправляют SOS, а службы принимают эти сигналы на своём пульте.": [
    "Jardam («жардам») — Бишкек үчүн сайт. Жашоочулар окуяларды картадан көрүп, жаңылары тууралуу кабарлайт жана SOS жөнөтөт, ал эми кызматтар бул сигналдарды өз пультунда кабыл алат.",
    "Jardam (“жардам” means “help”) is a website for Bishkek. Residents see incidents on a map, report new ones and send SOS, and services receive these signals on their console.",
  ],
  "Экраны на этой странице — примеры, данные в них вымышленные.": [
    "Бул барактагы экрандар — мисал, алардагы маалыматтар ойдон чыгарылган.",
    "The screens on this page are examples with made-up data.",
  ],
  "2 с": ["2 с", "2 s"],
  "удерживать SOS, чтобы сигнал не ушёл случайно": [
    "сигнал кокустан кетпеши үчүн SOSту басып туруу",
    "of holding SOS, so a signal is not sent by accident",
  ],
  "100 м": ["100 м", "100 m"],
  "шаг сетки: точный адрес на общей карте не виден": [
    "тор кадамы: жалпы картада так дарек көрүнбөйт",
    "grid step: the exact address is not shown on the public map",
  ],
  "3": ["3", "3"],
  "языка: кыргызский, русский, английский": ["тил: кыргызча, орусча, англисче", "languages: Kyrgyz, Russian, English"],
  "Карта происшествий": ["Окуялар картасы", "Incident map"],
  "Пожары, ДТП, подтопления и другие события, которые происходят сейчас, а также официальные предупреждения с зоной на карте.": [
    "Азыр болуп жаткан өрт, жол кырсыгы, суу каптоо жана башка окуялар, ошондой эле картада аймагы көрсөтүлгөн расмий эскертүүлөр.",
    "Fires, road accidents, flooding and other events happening now, plus official warnings with their area on the map.",
  ],
  "Фильтр по категориям": ["Категориялар боюнча чыпка", "Filter by category"],
  "Смотреть можно без входа": ["Кирбей эле көрүүгө болот", "No sign-in needed to look"],
  "Отметьте место, выберите, что случилось, добавьте подробности и фото. Похожие сообщения рядом складываются в одно событие, а не в десяток точек.": [
    "Жерди белгилеп, эмне болгонун тандаңыз, толук маалымат жана сүрөт кошуңуз. Жакын жердеги окшош билдирүүлөр ондогон чекит эмес, бир окуя болуп бириктирилет.",
    "Mark the place, choose what happened, add details and a photo. Similar reports nearby are merged into one event instead of a dozen points.",
  ],
  "Фото увидят только службы": ["Сүрөттү кызматтар гана көрөт", "Only services see the photo"],
  "Рядом — это до 300 метров и в пределах 2 часов": [
    "Жакын дегени — 300 метрге чейин жана 2 сааттын ичинде",
    "Nearby means within 300 metres and 2 hours",
  ],
  "Вода на дороге, не проехать": ["Жолдо суу, өтүү мүмкүн эмес", "Water on the road, impassable"],
  "SOS и пульт служб": ["SOS жана кызматтардын пульту", "SOS and the service console"],
  "Удерживайте SOS две секунды — службы получат сигнал с вашим местом. В пульте SOS стоит первым, у каждого сигнала идёт таймер, а оператор принимает его и ведёт до закрытия.": [
    "SOSту эки секунд басып туруңуз — кызматтар жайгашкан жериңиз менен сигнал алат. Пультта SOS биринчи турат, ар бир сигналдын таймери жүрөт, оператор аны кабыл алып, жабылганга чейин алып барат.",
    "Hold SOS for two seconds and services get a signal with your location. On the console SOS comes first, every signal has a timer, and an operator accepts it and follows it until it is closed.",
  ],
  "Вы видите, принят ли ваш сигнал": ["Сигналыңыз кабыл алынганын көрөсүз", "You see whether your signal was accepted"],
  "Действия операторов записываются в журнал": [
    "Операторлордун аракеттери журналга жазылат",
    "Operator actions are written to a log",
  ],
  "Это замена 112?": ["Бул 112нин ордуна өтөбү?", "Does it replace 112?"],
  "Нет. Jardam не связан с 112. Если опасно сейчас, сначала позвоните.": [
    "Жок. Jardam 112 менен байланышкан эмес. Азыр коркунучтуу болсо, адегенде чалыңыз.",
    "No. Jardam is not connected to 112. If you are in danger now, call first.",
  ],
  "Нужен ли аккаунт?": ["Аккаунт керекпи?", "Do I need an account?"],
  "Карту видно без входа. Чтобы сообщить о происшествии или отправить SOS, нужно войти.": [
    "Карта кирбей эле көрүнөт. Окуя тууралуу кабарлоо же SOS жөнөтүү үчүн кирүү керек.",
    "The map is visible without signing in. To report an incident or send SOS you need to sign in.",
  ],
  "Кто видит, где я?": ["Кайда экенимди ким көрөт?", "Who sees where I am?"],
  "Службы видят точное место. На общей карте точка показана примерно.": [
    "Кызматтар так жерди көрөт. Жалпы картада чекит болжол менен көрсөтүлөт.",
    "Services see the exact place. On the public map the point is approximate.",
  ],
  "Всё ли видно на общей карте?": ["Жалпы картада баары көрүнөбү?", "Is everything on the public map?"],
  "Нет. SOS и насильственные преступления жителям не показываются, закрытые события с карты убираются.": [
    "Жок. SOS жана зомбулук кылмыштары жашоочуларга көрсөтүлбөйт, жабылган окуялар картадан алынат.",
    "No. SOS and violent crimes are not shown to residents, and closed events are removed from the map.",
  ],
  "Приедет ли наряд сам?": ["Топ өзү эле келеби?", "Is a crew dispatched automatically?"],
  "Нет. Сигнал попадает в очередь к оператору, и решает человек.": [
    "Жок. Сигнал оператордун кезегине түшөт, чечимди адам кабыл алат.",
    "No. The signal goes into an operator’s queue and a person decides.",
  ],
  "Это уже настоящая служба?": ["Бул чыныгы кызматпы?", "Is this a real service yet?"],
  "Пока это демонстрационный проект: не рассчитывайте на него в настоящей беде.": [
    "Азырынча бул демонстрациялык долбоор: чыныгы кырсыкта ага ишенбеңиз.",
    "For now it is a demo project: do not rely on it in a real emergency.",
  ],
  "Разрушения после толчков": ["Жер титирөөдөн кийинки кыйроо", "Quake damage"],
  "Сель или оползень": ["Сел же жер көчкү", "Mudflow or landslide"],
  "Утечка газа": ["Газдын чыгып кетиши", "Gas leak"],
  "Подземные толчки": ["Жер титирөө", "Earth tremors"],
  "Сильный мороз": ["Катуу суук", "Severe frost"],
  "Сильная жара": ["Катуу ысык", "Extreme heat"],
  "Снегопад и гололёд": ["Кар жаашы жана тоңголок", "Snowfall and black ice"],
  "Сель и оползни": ["Сел жана жер көчкү", "Mudflows and landslides"],
  "Лавинная опасность": ["Кар көчкү коркунучу", "Avalanche danger"],
  "Загрязнение воздуха": ["Абанын булганышы", "Air pollution"],
  "Сильный ветер": ["Катуу шамал", "Strong wind"],
  "Отключение света, газа или воды": ["Жарык, газ же суу өчүрүлөт", "Power, gas or water outage"],
  "Паводок": ["Суу ташкыны", "High water"],
  "Внимание": ["Көңүл буруңуз", "Advisory"],
  "Опасно": ["Коркунучтуу", "Dangerous"],
  "Очень опасно": ["Өтө коркунучтуу", "Very dangerous"],
  "Сигналы": ["Сигналдар", "Signals"],
  "Объявления": ["Жарыялар", "Announcements"],
  "Объявления: {n}": ["Жарыялар: {n}", "Announcements: {n}"],
  "Загружаем объявления…": ["Жарыялар жүктөлүүдө…", "Loading announcements…"],
  "Действующих объявлений нет.": ["Күчүндөгү жарыя жок.", "No active announcements."],
  "Новое объявление": ["Жаңы жарыя", "New announcement"],
  "Что объявляем": ["Эмнени жарыялайбыз", "What to announce"],
  "Уровень опасности": ["Коркунуч деңгээли", "Danger level"],
  "Заголовок": ["Аталышы", "Headline"],
  "Что делать жителям": ["Жашоочулар эмне кылышы керек", "What residents should do"],
  "Где": ["Кайда", "Where"],
  "Весь город": ["Бүт шаар", "Whole city"],
  "Сколько действует": ["Канча убакыт күчүндө", "How long it lasts"],
  "3 часа": ["3 саат", "3 hours"],
  "12 часов": ["12 саат", "12 hours"],
  "Сутки": ["Бир сутка", "24 hours"],
  "3 дня": ["3 күн", "3 days"],
  "Опубликовать": ["Жарыялоо", "Publish"],
  "Объявление увидят все жители. Проверьте текст.": ["Жарыяны бардык жашоочулар көрөт. Текстти текшериңиз.", "All residents will see it. Check the text."],
  "Не удалось опубликовать объявление": ["Жарыяны жарыялоо ишке ашкан жок", "Could not publish the announcement"],
  "Не удалось снять объявление": ["Жарыяны алып салуу ишке ашкан жок", "Could not withdraw the announcement"],
  "Снять": ["Алып салуу", "Withdraw"],
  "Снять объявление «{title}»?": ["«{title}» жарыясы алынсынбы?", "Withdraw «{title}»?"],
  "до {time}": ["{time} чейин", "until {time}"],
  "без срока": ["мөөнөтсүз", "no end time"],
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
