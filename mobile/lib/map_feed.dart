import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:latlong2/latlong.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api.dart';
import 'models.dart';

/// 'minLon,minLat,maxLon,maxLat' для запроса видимой части карты.
String bboxParam({required double west, required double south, required double east, required double north}) => [
  west.clamp(-180.0, 180.0),
  south.clamp(-90.0, 90.0),
  east.clamp(-180.0, 180.0),
  north.clamp(-90.0, 90.0),
].map((v) => v.toStringAsFixed(5)).join(',');

/// Данные карты: загрузка по видимой области, опрос, кэш последнего ответа.
class MapFeed extends ChangeNotifier {
  MapFeed({
    required this.fetchIncidents,
    required this.fetchAlerts,
    this.debounce = const Duration(milliseconds: 400),
    this.interval = const Duration(seconds: 15),
  });

  final Future<List<dynamic>> Function(String bbox) fetchIncidents;
  final Future<List<dynamic>> Function(double lat, double lon) fetchAlerts;
  final Duration debounce;
  final Duration interval;

  List<Incident> incidents = [];
  List<AlertItem> alerts = [];
  bool loading = false;
  String? error;

  /// На экране то, что сохранили в прошлый раз.
  bool fromCache = false;

  String? _bbox;
  LatLng? _alertPoint;
  bool _paused = false;
  bool _disposed = false;
  bool _hasFresh = false;
  int _request = 0;
  Timer? _debounce;
  Timer? _poll;

  /// Вызывается на каждое движение карты, поэтому сразу никого не оповещает.
  void setView(String bbox, LatLng alertPoint) {
    if (bbox == _bbox && alertPoint == _alertPoint) return;
    _bbox = bbox;
    _alertPoint = alertPoint;
    _request++; // ответ для прежней области уже не нужен
    if (_paused) return;
    _debounce?.cancel();
    _debounce = Timer(debounce, load);
  }

  Future<void> load() async {
    final bbox = _bbox;
    final point = _alertPoint;
    if (bbox == null || point == null || _disposed) return;
    _debounce?.cancel();
    final request = ++_request;
    _startPolling();
    loading = true;
    notifyListeners();
    try {
      final results = await Future.wait([fetchIncidents(bbox), fetchAlerts(point.latitude, point.longitude)]);
      if (_disposed || request != _request) return;
      incidents = parseIncidents(results[0]);
      alerts = parseAlerts(results[1]);
      error = null;
      fromCache = false;
      _hasFresh = true;
      unawaited(_store(results[0], results[1]));
    } on ApiException catch (e) {
      if (_disposed || request != _request) return;
      error = e.message;
    }
    loading = false;
    notifyListeners();
  }

  void _startPolling() {
    if (_paused || (_poll?.isActive ?? false)) return;
    _poll = Timer.periodic(interval, (_) {
      // Медленный ответ не перебиваем новым запросом.
      if (!loading) load();
    });
  }

  /// Приложение ушло в фон.
  void pause() {
    _paused = true;
    _debounce?.cancel();
    _poll?.cancel();
  }

  void resume() {
    if (!_paused) return;
    _paused = false;
    unawaited(load());
  }

  /// Показать сохранённое, пока свежее ещё не пришло.
  Future<void> restore() async {
    try {
      final saved = (await SharedPreferences.getInstance()).getString(mapCacheKey);
      if (saved == null || _disposed || _hasFresh) return;
      final data = jsonDecode(saved) as Map<String, dynamic>;
      incidents = parseIncidents(data['incidents'] as List);
      alerts = parseAlerts(data['alerts'] as List);
      fromCache = true;
      notifyListeners();
    } catch (_) {
      // испорченный кэш просто не показываем
    }
  }

  Future<void> _store(List<dynamic> features, List<dynamic> alertItems) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      if (_disposed) return; // вышли из аккаунта
      await prefs.setString(mapCacheKey, jsonEncode({'incidents': features, 'alerts': alertItems}));
    } catch (_) {}
  }

  @override
  void dispose() {
    _disposed = true;
    _debounce?.cancel();
    _poll?.cancel();
    super.dispose();
  }
}
