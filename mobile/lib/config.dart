import 'package:latlong2/latlong.dart';

/// Адрес бэкенда. Задаётся при запуске:
///   flutter run --dart-define=API_URL=http://192.168.1.10:8001
/// По умолчанию: эмулятор Android, где 10.0.2.2 = компьютер разработчика.
const apiUrl = String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8001');

/// Бишкек, площадь Ала-Тоо: центр карты, пока нет геопозиции.
const bishkek = LatLng(42.874621, 74.612204);

/// Радиус «рядом со мной», метры.
const nearbyRadiusM = 5000;
