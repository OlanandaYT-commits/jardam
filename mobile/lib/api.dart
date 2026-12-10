import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import 'config.dart';
import 'models.dart';

class ApiException implements Exception {
  ApiException(this.message, [this.status]);

  final String message;
  final int? status;

  @override
  String toString() => message;
}

/// Клиент API бэкенда. Хранит токены и сам обновляет access по refresh.
class Api {
  Api._();

  static final Api instance = Api._();

  static const _accessKey = 'jardam.access';
  static const _refreshKey = 'jardam.refresh';

  final _http = http.Client();
  String? _access;
  String? _refresh;

  bool get isLoggedIn => _access != null;

  Future<void> loadTokens() async {
    final prefs = await SharedPreferences.getInstance();
    _access = prefs.getString(_accessKey);
    _refresh = prefs.getString(_refreshKey);
  }

  Future<void> _saveTokens(String access, [String? refresh]) async {
    _access = access;
    if (refresh != null) _refresh = refresh;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_accessKey, access);
    if (refresh != null) await prefs.setString(_refreshKey, refresh);
  }

  Future<void> logout() async {
    _access = null;
    _refresh = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_accessKey);
    await prefs.remove(_refreshKey);
  }

  Uri _uri(String path, [Map<String, String>? query]) =>
      Uri.parse('$apiUrl/api/v1$path').replace(queryParameters: query);

  Future<dynamic> _send(
    String method,
    String path, {
    Object? body,
    Map<String, String>? query,
    bool retried = false,
  }) async {
    final request = http.Request(method, _uri(path, query))
      ..headers['Content-Type'] = 'application/json'
      ..headers['Accept'] = 'application/json';
    if (_access != null) request.headers['Authorization'] = 'Bearer $_access';
    if (body != null) request.body = jsonEncode(body);

    final http.Response response;
    try {
      response = await http.Response.fromStream(await _http.send(request).timeout(const Duration(seconds: 15)));
    } catch (_) {
      throw ApiException('Нет связи с сервером ($apiUrl)');
    }

    if (response.statusCode == 401 && !retried && await _refreshAccess()) {
      return _send(method, path, body: body, query: query, retried: true);
    }

    final text = utf8.decode(response.bodyBytes);
    final data = text.isEmpty ? null : jsonDecode(text);
    if (response.statusCode >= 400) {
      throw ApiException(_errorText(data) ?? 'Ошибка ${response.statusCode}', response.statusCode);
    }
    return data;
  }

  String? _errorText(dynamic data) {
    if (data is Map && data['detail'] != null) return data['detail'].toString();
    if (data is Map && data.isNotEmpty) {
      final first = data.values.first;
      return first is List ? first.join(', ') : first.toString();
    }
    return null;
  }

  Future<bool> _refreshAccess() async {
    if (_refresh == null) return false;
    try {
      final response = await _http.post(
        _uri('/auth/refresh/'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'refresh': _refresh}),
      );
      if (response.statusCode != 200) {
        await logout();
        return false;
      }
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      await _saveTokens(data['access'] as String);
      return true;
    } catch (_) {
      return false;
    }
  }

  // --- Авторизация ---

  Future<AppUser> login(String phone, String code) async {
    final data = await _send('POST', '/auth/login/', body: {'phone': phone, 'code': code}) as Map<String, dynamic>;
    await _saveTokens(data['access'] as String, data['refresh'] as String);
    return AppUser.fromJson(data['user'] as Map<String, dynamic>);
  }

  Future<AppUser> register(String phone, String password, String name) async {
    final data = await _send(
      'POST',
      '/auth/register/',
      body: {'phone': phone, 'password': password, 'display_name': name},
    ) as Map<String, dynamic>;
    await _saveTokens(data['access'] as String, data['refresh'] as String);
    return AppUser.fromJson(data['user'] as Map<String, dynamic>);
  }

  Future<AppUser> me() async => AppUser.fromJson(await _send('GET', '/auth/me/') as Map<String, dynamic>);

  // --- Карта ---

  Future<List<Incident>> incidentsNear(double lat, double lon, {int radiusM = nearbyRadiusM}) async {
    final data = await _send(
      'GET',
      '/incidents/',
      query: {'lat': '$lat', 'lon': '$lon', 'radius_m': '$radiusM'},
    ) as Map<String, dynamic>;
    return (data['features'] as List).map((f) => Incident.fromFeature(f as Map<String, dynamic>)).toList();
  }

  Future<List<AlertItem>> alertsAt(double lat, double lon) async {
    final data = await _send('GET', '/alerts/', query: {'lat': '$lat', 'lon': '$lon'}) as List;
    return data.map((a) => AlertItem.fromJson(a as Map<String, dynamic>)).toList();
  }

  // --- Сообщения и SOS ---

  /// Сообщить о происшествии. [incidentId] — «я тоже вижу» существующее.
  Future<Incident> report({
    required String category,
    required double lat,
    required double lon,
    String description = '',
    int accuracyM = 50,
    String? incidentId,
  }) async {
    final data = await _send(
      'POST',
      '/reports/',
      body: {
        'category': category,
        'lat': lat,
        'lon': lon,
        'description': description,
        'accuracy_m': accuracyM,
        if (incidentId != null) 'incident_id': incidentId,
      },
    ) as Map<String, dynamic>;
    return Incident.fromFeature(data);
  }

  /// SOS: скрытый сигнал ближайшим службам. Возвращает число служб, которым он ушёл.
  Future<int> sos({required double lat, required double lon, bool silent = false}) async {
    final data = await _send(
      'POST',
      '/sos/',
      body: {
        'lat': lat,
        'lon': lon,
        'silent': silent,
        'device_info': {'app': 'jardam_mobile'},
      },
    ) as Map<String, dynamic>;
    return (data['dispatches'] as List).length;
  }
}
