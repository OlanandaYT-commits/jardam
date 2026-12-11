import 'package:geolocator/geolocator.dart';

class GeoFix {
  const GeoFix(this.lat, this.lon, [this.accuracyM]);

  final double lat;
  final double lon;
  final double? accuracyM;
}

const locationTimeout = Duration(seconds: 10);
const _freshEnough = Duration(seconds: 30);

Future<GeoFix?>? _inFlight;

/// Где мы. null — выключено, запрещено или не ответило за 10 секунд.
/// Параллельные вызовы ждут один запрос: второй диалог разрешения вызвал бы ошибку.
Future<GeoFix?> locate() => _inFlight ??= _locate().whenComplete(() {
  _inFlight = null;
});

Future<GeoFix?> _locate() async {
  try {
    if (!await Geolocator.isLocationServiceEnabled()) return null;
    var permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) permission = await Geolocator.requestPermission();
    if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) return null;

    Position? position;
    try {
      final last = await Geolocator.getLastKnownPosition();
      if (last != null && DateTime.now().difference(last.timestamp).abs() < _freshEnough) position = last;
    } catch (_) {
      // не везде поддерживается
    }
    position ??= await Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, timeLimit: locationTimeout),
    ).timeout(locationTimeout);
    return GeoFix(position.latitude, position.longitude, position.accuracy);
  } catch (_) {
    return null; // эмулятор без GPS, таймаут и т. п.
  }
}
