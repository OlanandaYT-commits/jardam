import 'package:latlong2/latlong.dart';

/// Адрес бэкенда. По умолчанию живой сервер (Vercel), локальный задаётся при запуске:
///   flutter run --dart-define=API_URL=http://10.0.2.2:8001
const apiUrl = String.fromEnvironment('API_URL', defaultValue: 'https://jardam-eight.vercel.app');

/// Обычный запрос к проснувшемуся серверу.
const requestTimeout = Duration(seconds: 15);

/// Бесплатный сервер засыпает без запросов и просыпается около минуты.
const serverIdleSleep = Duration(minutes: 10);
const wakeNoticeDelay = Duration(seconds: 3);
const wakeAttemptTimeout = Duration(seconds: 70);
const wakeRetryDelay = Duration(seconds: 3);
const wakeDeadline = Duration(seconds: 100);

/// Бишкек, площадь Ала-Тоо: центр карты, пока нет геопозиции.
const bishkek = LatLng(42.874621, 74.612204);
