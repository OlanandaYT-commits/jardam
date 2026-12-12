import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Языки приложения: код и название на самом языке.
const languages = {'ky': 'Кыргызча', 'ru': 'Русский', 'en': 'English'};

const _key = 'jardam.lang';

final lang = ValueNotifier<String>('ru');

/// Выбранный раньше, иначе язык телефона, иначе русский.
Future<void> loadLang(String deviceCode) async {
  String? saved;
  try {
    saved = (await SharedPreferences.getInstance()).getString(_key);
  } catch (_) {}
  final code = saved ?? deviceCode;
  lang.value = languages.containsKey(code) ? code : 'ru';
}

Future<void> setLang(String code) async {
  lang.value = code;
  try {
    await (await SharedPreferences.getInstance()).setString(_key, code);
  } catch (_) {}
}

/// Русский текст — это ключ. Незнакомое (например, ответ сервера) остаётся как есть.
String tr(String key, [Map<String, Object> args = const {}]) {
  final pair = translations[key];
  var text = switch (lang.value) {
    'ky' => pair?.$1 ?? key,
    'en' => pair?.$2 ?? key,
    _ => key,
  };
  args.forEach((name, value) => text = text.replaceAll('{$name}', '$value'));
  return text;
}

class LanguageButton extends StatelessWidget {
  const LanguageButton({super.key});

  @override
  Widget build(BuildContext context) => PopupMenuButton<String>(
    icon: const Icon(Icons.language),
    tooltip: tr('Язык'),
    initialValue: lang.value,
    onSelected: setLang,
    itemBuilder: (_) => [for (final e in languages.entries) PopupMenuItem(value: e.key, child: Text(e.value))],
  );
}

/// Для каждого ключа: (кыргызча, english). Полноту проверяет test/i18n_test.dart.
const translations = <String, (String, String)>{
  'Язык': ('Тил', 'Language'),
  'Тема': ('Тема', 'Theme'),
  'Светлая': ('Жарык', 'Light'),
  'Тёмная': ('Караңгы', 'Dark'),
  'Включите геолокацию на телефоне': ('Телефондон геолокацияны күйгүзүңүз', 'Turn on location on your phone'),
  'Нет доступа к геолокации': ('Геолокацияга уруксат жок', 'No access to location'),
  'Не удалось определить местоположение': ('Жайгашкан жерди аныктоо мүмкүн болбоду', 'Could not find your location'),
  'Моё местоположение': ('Менин жайгашкан жерим', 'My location'),
  'Повернуть на север': ('Түндүккө буруу', 'Face north'),
  'Проверяем вход…': ('Кирүү текшерилүүдө…', 'Checking your sign-in…'),
  'Повторить': ('Кайталоо', 'Retry'),
  'Выйти': ('Чыгуу', 'Sign out'),
  'Обновить': ('Жаңыртуу', 'Refresh'),
  'Войти': ('Кирүү', 'Sign in'),

  'Приложение для жителей. Службам — пульт на сайте': (
    'Тиркеме жашоочулар үчүн. Кызматтар үчүн — сайттагы пульт',
    'This app is for residents. Services use the console on the website',
  ),
  'Сессия истекла. Войдите ещё раз': ('Сессия бүттү. Кайра кириңиз', 'Session expired. Sign in again'),
  'Нет связи с сервером': ('Сервер менен байланыш жок', 'Cannot reach the server'),
  'Сервер ответил непонятно. Попробуйте позже': (
    'Сервердин жообу түшүнүксүз. Кийинчерээк аракет кылыңыз',
    'Unexpected server response. Try again later',
  ),
  'Ошибка сервера ({status})': ('Сервердин катасы ({status})', 'Server error ({status})'),
  'Нет связи': ('Байланыш жок', 'No connection'),

  'Карта происшествий Бишкека и кнопка SOS': (
    'Бишкектин окуялар картасы жана SOS баскычы',
    'Bishkek incident map and SOS button',
  ),
  'Телефон': ('Телефон', 'Phone'),
  'Имя (необязательно)': ('Аты (милдеттүү эмес)', 'Name (optional)'),
  'Пароль': ('Сырсөз', 'Password'),
  'Получить код': ('Код алуу', 'Get code'),
  'Код из СМС': ('СМС код', 'SMS code'),
  'Демо: подойдёт код 0000': ('Демо: 0000 коду жарайт', 'Demo: code 0000 works'),
  'Другой номер': ('Башка номер', 'Different number'),
  'Неверный код': ('Код туура эмес', 'Wrong code'),
  'Введите номер телефона, например +996 700 123 456': (
    'Телефон номерин жазыңыз, мисалы +996 700 123 456',
    'Enter a phone number, e.g. +996 700 123 456',
  ),
  'Не короче 8 символов и не только цифры': (
    'Кеминде 8 белги, жалаң сан болбосун',
    'At least 8 characters, not only digits',
  ),
  'Зарегистрироваться': ('Катталуу', 'Sign up'),
  'У меня уже есть аккаунт': ('Менде аккаунт бар', 'I already have an account'),
  'Первый раз? Регистрация': ('Биринчи жолубу? Катталуу', 'First time? Sign up'),
  'Экстренные телефоны': ('Шашылыш телефондор', 'Emergency numbers'),

  'Пожар': ('Өрт', 'Fire'),
  'Подтопление': ('Суу каптоо', 'Flooding'),
  'ДТП': ('Жол кырсыгы', 'Road accident'),
  'Разрушения после толчков': ('Жер титирөөдөн кийинки кыйроо', 'Quake damage'),
  'Сель или оползень': ('Сел же жер көчкү', 'Mudflow or landslide'),
  'Утечка газа': ('Газдын чыгып кетиши', 'Gas leak'),
  'Медицина': ('Медицина', 'Medical'),
  'Имущественное преступление': ('Мүлккө каршы кылмыш', 'Property crime'),
  'Другое': ('Башка', 'Other'),

  'Новое': ('Жаңы', 'New'),
  'Подтверждено': ('Ырасталды', 'Confirmed'),
  'В работе': ('Иштелүүдө', 'In progress'),
  'Закрыто': ('Жабылды', 'Closed'),
  'Ложный вызов': ('Жалган чакыруу', 'False alarm'),

  'только что': ('азыр эле', 'just now'),
  '{n} мин назад': ('{n} мүн мурун', '{n} min ago'),
  '{n} ч назад': ('{n} саат мурун', '{n} h ago'),

  'Спасибо! Сообщение передано службам.': (
    'Рахмат! Билдирүү кызматтарга берилди.',
    'Thank you! Your report was passed to the services.',
  ),
  'Подтверждение отправлено': ('Ырастоо жөнөтүлдү', 'Confirmation sent'),
  'Показаны сохранённые данные': ('Сакталган маалымат көрсөтүлдү', 'Showing saved data'),
  'Сообщить': ('Кабарлоо', 'Report'),
  'Нажмите на карту, где вы': ('Кайда экениңизди картадан басыңыз', 'Tap the map where you are'),
  'Отправить SOS сюда': ('SOSту ушул жерден жөнөтүү', 'Send SOS here'),
  'Отмена': ('Жокко чыгаруу', 'Cancel'),

  'сообщений: {n}': ('билдирүүлөр: {n}', 'reports: {n}'),
  'Место показано примерно (±{n} м)': ('Орду болжол менен көрсөтүлгөн (±{n} м)', 'Location is approximate (±{n} m)'),
  'Я тоже это вижу': ('Мен да көрүп турам', 'I see it too'),
  'Что случилось?': ('Эмне болду?', 'What happened?'),
  'Место: ваша геопозиция': ('Орду: сиздин геопозицияңыз', 'Location: where you are'),
  'Место: центр карты (геопозиция недоступна)': (
    'Орду: картанын борбору (геопозиция жеткиликсиз)',
    'Location: map centre (your location is unavailable)',
  ),
  'Описание (необязательно)': ('Сүрөттөмө (милдеттүү эмес)', 'Description (optional)'),
  'Снять': ('Тартуу', 'Take photo'),
  'Из галереи': ('Галереядан', 'From gallery'),
  'Убрать фото': ('Сүрөттү өчүрүү', 'Remove photo'),
  'Не удалось получить фото': ('Сүрөттү алуу мүмкүн болгон жок', 'Could not get the photo'),
  'Фото увидят только службы.': ('Сүрөттү кызматтар гана көрөт.', 'Only services will see the photo.'),
  'Отправить': ('Жөнөтүү', 'Send'),

  'ещё {n}': ('дагы {n}', '{n} more'),

  'пожарные': ('өрт өчүрүү', 'fire'),
  'милиция': ('милиция', 'police'),
  'скорая': ('тез жардам', 'ambulance'),
  'спасатели': ('куткаруучулар', 'rescue'),
  'Не удалось открыть телефон. Наберите {number}': (
    'Телефонду ачуу мүмкүн болгон жок. {number} номерин териңиз',
    'Could not open the dialler. Dial {number}',
  ),
  'Позвонить 112': ('112ге чалуу', 'Call 112'),
  'Сервер просыпается…': ('Сервер ойгонуп жатат…', 'The server is waking up…'),
  'Обычно это занимает около минуты': ('Адатта бир мүнөттөй убакыт алат', 'This usually takes about a minute'),

  'Удерживайте кнопку SOS 2 секунды': ('SOS баскычын 2 секунд басып туруңуз', 'Hold the SOS button for 2 seconds'),
  'SOS: удерживайте две секунды, чтобы отправить сигнал службам': (
    'SOS: кызматтарга сигнал жөнөтүү үчүн эки секунд басып туруңуз',
    'SOS: hold for two seconds to alert the services',
  ),
  'держите': ('кармаңыз', 'hold'),
  'держать 2 с': ('2 с басуу', 'hold 2 s'),

  'Не получилось узнать, где вы': ('Кайда экениңизди аныктай алган жокпуз', 'We could not find your location'),
  'Разрешите доступ к геолокации или отметьте место сами.': (
    'Геолокацияга уруксат бериңиз же жерди өзүңүз белгилеңиз.',
    'Allow location access or mark the place yourself.',
  ),
  'Сигнал не отправлен': ('Сигнал жөнөтүлгөн жок', 'Signal not sent'),
  'Нет связи или ошибка сервера. Позвоните службам.': (
    'Байланыш жок же серверде ката. Кызматтарга чалыңыз.',
    'No connection or a server error. Call the services.',
  ),
  'Слишком много сигналов подряд': ('Катары менен өтө көп сигнал', 'Too many signals in a row'),
  'Подождите минуту.': ('Бир мүнөт күтүңүз.', 'Wait a minute.'),
  'Сигнал записан, но служб рядом нет': (
    'Сигнал жазылды, бирок жакын жерде кызмат жок',
    'Signal saved, but no service is nearby',
  ),
  'Ни одна служба не подключена. Позвоните сами.': (
    'Бир да кызмат туташкан эмес. Өзүңүз чалыңыз.',
    'No service is connected. Call yourself.',
  ),
  'Сигнал отправлен': ('Сигнал жөнөтүлдү', 'Signal sent'),
  'Ждём, пока оператор его примет.': ('Оператор кабыл алганын күтүп жатабыз.', 'Waiting for an operator to accept it.'),
  'Сигнал принят': ('Сигнал кабыл алынды', 'Signal accepted'),
  '{name}: оператор видит ваш сигнал.': (
    '{name}: оператор сигналыңызды көрүп турат.',
    '{name}: an operator sees your signal.',
  ),
  'Оператор видит ваш сигнал.': ('Оператор сигналыңызды көрүп турат.', 'An operator sees your signal.'),
  'Службы работают по вашему сигналу': (
    'Кызматтар сигналыңыз боюнча иштеп жатат',
    'Services are working on your signal',
  ),
  'Вызов закрыт': ('Чакыруу жабылды', 'Call closed'),
  'Если помощь ещё нужна, звоните 112 или отправьте SOS снова.': (
    'Жардам дагы керек болсо, 112ге чалыңыз же SOSту кайра жөнөтүңүз.',
    'If you still need help, call 112 or send SOS again.',
  ),
  'Определяем, где вы…': ('Кайда экениңиз аныкталууда…', 'Finding your location…'),
  'Разрешите доступ к геолокации, если телефон спросит.': (
    'Телефон сураса, геолокацияга уруксат бериңиз.',
    'Allow location access if the phone asks.',
  ),
  'Отправляем сигнал…': ('Сигнал жөнөтүлүүдө…', 'Sending the signal…'),
  'Нет связи: статус мог измениться.': (
    'Байланыш жок: абал өзгөрүшү мүмкүн.',
    'No connection: the status may have changed.',
  ),
  'Отметить на карте': ('Картадан белгилөө', 'Mark on the map'),
  'Закрыть': ('Жабуу', 'Close'),
  'Понятно': ('Түшүндүм', 'Got it'),
};
