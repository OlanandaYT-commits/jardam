import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import 'config.dart';
import 'models.dart';
import 'phone.dart';
import 'i18n.dart';

const citizenOnlyMessage = 'Приложение для жителей. Службам — пульт на сайте';
const sessionExpiredMessage = 'Сессия истекла. Войдите ещё раз';
const noConnectionMessage = 'Нет связи с сервером';
const badResponseMessage = 'Сервер ответил непонятно. Попробуйте позже';

/// Ключ кэша карты в SharedPreferences: стирается при выходе.
const mapCacheKey = 'jardam.cache.map';

class ApiException implements Exception {
  ApiException(this.message, [this.status]);

  final String message;
  final int? status;

  @override
  String toString() => message;
}

/// Клиент API бэкенда: токены, пробуждение сервера, обновление access по refresh.
class Api {
  Api({
    http.Client? client,
    this._storage = const FlutterSecureStorage(),
    String baseUrl = apiUrl,
    this.timeout = requestTimeout,
    this.noticeDelay = wakeNoticeDelay,
    this.retryDelay = wakeRetryDelay,
    this.attemptTimeout = wakeAttemptTimeout,
    this.deadline = wakeDeadline,
  }) : _client = client ?? http.Client(),
       _base = baseUrl.replaceFirst(RegExp(r'/+$'), '');

  static const _accessKey = 'jardam.access';
  static const _refreshKey = 'jardam.refresh';
  static const _roleKey = 'jardam.role';

  final http.Client _client;
  final FlutterSecureStorage _storage;
  final String _base;
  final Duration timeout;
  final Duration noticeDelay;
  final Duration retryDelay;
  final Duration attemptTimeout;
  final Duration deadline;

  String? _access;
  String? _refresh;

  /// Растёт при каждом входе и выходе: ответы из прошлой сессии ничего не меняют.
  int _session = 0;
  Future<void>? _refreshing;
  Future<void>? _waking;
  DateTime? _awakeAt;

  final loggedIn = ValueNotifier<bool>(false);

  /// true, пока ждём, что сервер проснётся.
  final waking = ValueNotifier<bool>(false);

  /// Подтверждено, что вошёл житель. Без этого карту не показываем.
  bool roleConfirmed = false;

  /// Почему вернулись на экран входа.
  String? notice;

  // --- Хранение токенов ---

  Future<void> loadTokens() async {
    String? access, refresh, role;
    try {
      access = await _storage.read(key: _accessKey);
      refresh = await _storage.read(key: _refreshKey);
      role = await _storage.read(key: _roleKey);
    } catch (_) {
      // Хранилище не расшифровать (например, после восстановления телефона).
      await _forget();
    }

    // Перенос из SharedPreferences, где токены лежали в старой версии.
    try {
      final prefs = await SharedPreferences.getInstance();
      final oldAccess = prefs.getString(_accessKey);
      final oldRefresh = prefs.getString(_refreshKey);
      if (access == null && oldAccess != null) {
        access = oldAccess;
        refresh = oldRefresh;
        // access пишем последним: пока его нет, перенос повторится.
        if (oldRefresh != null) await _storage.write(key: _refreshKey, value: oldRefresh);
        await _storage.write(key: _accessKey, value: oldAccess);
      }
      await prefs.remove(_accessKey);
      await prefs.remove(_refreshKey);
    } catch (_) {
      // Не перенеслось: старая копия остаётся до следующего запуска.
    }

    _access = access;
    _refresh = refresh;
    roleConfirmed = access != null && role == 'citizen';
    loggedIn.value = access != null;
  }

  Future<void> _save(String key, String value) async {
    try {
      await _storage.write(key: key, value: value);
    } catch (_) {
      // Сессия поживёт в памяти до перезапуска.
    }
  }

  Future<void> _forget() async {
    for (final key in [_accessKey, _refreshKey, _roleKey]) {
      try {
        await _storage.delete(key: key);
      } catch (_) {}
    }
  }

  Future<void> _endSession([String? reason]) async {
    _session++;
    _access = null;
    _refresh = null;
    roleConfirmed = false;
    notice = reason;
    loggedIn.value = false;
    await _forget();
    try {
      await (await SharedPreferences.getInstance()).remove(mapCacheKey);
    } catch (_) {}
  }

  // --- Транспорт ---

  Uri _uri(String path, [Map<String, String>? query]) =>
      Uri.parse('$_base/api/v1$path').replace(queryParameters: query);

  Future<http.Response> _raw(
    String method,
    String path, {
    Object? body,
    Map<String, String>? query,
    String? token,
    Duration? limit,
    String? photoPath,
  }) async {
    final http.BaseRequest request;
    if (photoPath != null && body is Map<String, Object?>) {
      // Фото уходит только как multipart/form-data.
      request = http.MultipartRequest(method, _uri(path, query))
        ..fields.addAll({for (final e in body.entries) e.key: '${e.value}'})
        ..files.add(await http.MultipartFile.fromPath('photo', photoPath));
    } else {
      final plain = http.Request(method, _uri(path, query))..headers['Content-Type'] = 'application/json';
      if (body != null) plain.body = jsonEncode(body);
      request = plain;
    }
    request.headers['Accept'] = 'application/json';
    if (token != null) request.headers['Authorization'] = 'Bearer $token';

    try {
      final response = await _client.send(request).then(http.Response.fromStream).timeout(limit ?? timeout);
      if (_isGatewayError(response.statusCode)) _awakeAt = null;
      return response;
    } catch (_) {
      _awakeAt = null;
      throw ApiException(noConnectionMessage);
    }
  }

  static bool _isGatewayError(int status) => status == 502 || status == 503 || status == 504;

  /// Дождаться, пока сервер ответит. Один общий запрос на всех ожидающих.
  Future<void> wake() {
    final awakeAt = _awakeAt;
    if (awakeAt != null && DateTime.now().difference(awakeAt) < serverIdleSleep) return Future.value();
    return _waking ??= _wake().whenComplete(() {
      _waking = null;
    });
  }

  Future<void> _wake() async {
    final slow = Timer(noticeDelay, () => waking.value = true);
    final watch = Stopwatch()..start();
    var failures = 0;
    try {
      while (true) {
        try {
          final response = await _client.get(_uri('/health/')).timeout(attemptTimeout);
          if (!_isGatewayError(response.statusCode)) {
            _awakeAt = DateTime.now();
            return;
          }
          waking.value = true;
        } on TimeoutException {
          waking.value = true;
        } catch (_) {
          // Нет сети: долго не ждём.
          if (++failures >= 3) throw ApiException(noConnectionMessage);
        }
        if (watch.elapsed >= deadline) throw ApiException(noConnectionMessage);
        await Future<void>.delayed(retryDelay);
      }
    } finally {
      slow.cancel();
      waking.value = false;
    }
  }

  Future<dynamic> _send(
    String method,
    String path, {
    Object? body,
    Map<String, String>? query,
    bool auth = true,
    Duration? limit,
    String? photoPath,
  }) async {
    final session = _session;
    await wake();
    // Пока ждали сервер, пользователь мог выйти: чужим именем не отправляем.
    if (auth && session != _session) throw ApiException(sessionExpiredMessage, 401);

    final used = auth ? _access : null;
    var response = await _raw(method, path, body: body, query: query, token: used, limit: limit, photoPath: photoPath);

    if (response.statusCode == 401 && used != null) {
      if (session == _session && _access == used) await _refreshAccess();
      final fresh = _access;
      if (session != _session || fresh == null) throw ApiException(sessionExpiredMessage, 401);
      response = await _raw(method, path, body: body, query: query, token: fresh, limit: limit, photoPath: photoPath);
      if (response.statusCode == 401) {
        if (session == _session) await _endSession(sessionExpiredMessage);
        throw ApiException(sessionExpiredMessage, 401);
      }
    }
    return _parse(response);
  }

  /// Не-JSON (страница ошибки прокси, заглушка Wi-Fi) не должен ронять приложение.
  dynamic _parse(http.Response response) {
    dynamic data;
    var readable = true;
    final text = utf8.decode(response.bodyBytes, allowMalformed: true);
    if (text.isNotEmpty) {
      try {
        data = jsonDecode(text);
      } on FormatException {
        readable = false;
      }
    }
    final status = response.statusCode;
    if (status >= 400)
      throw ApiException(_errorText(data) ?? tr('Ошибка сервера ({status})', {'status': status}), status);
    if (!readable) throw ApiException(badResponseMessage, status);
    return data;
  }

  static String? _errorText(dynamic data) {
    if (data is Map && data['detail'] != null) return data['detail'].toString();
    if (data is Map && data.isNotEmpty) {
      final first = data.values.first;
      return first is List ? first.join(', ') : first.toString();
    }
    return null;
  }

  static T _expect<T>(T Function() read) {
    try {
      return read();
    } catch (_) {
      throw ApiException(badResponseMessage);
    }
  }

  /// Параллельные 401 ждут одно общее обновление.
  Future<void> _refreshAccess() => _refreshing ??= _doRefresh().whenComplete(() {
    _refreshing = null;
  });

  Future<void> _doRefresh() async {
    final session = _session;
    final refresh = _refresh;
    if (refresh == null) return _endSession(sessionExpiredMessage);

    final response = await _raw('POST', '/auth/refresh/', body: {'refresh': refresh});
    if (session != _session) return;
    // Отказ только по существу. Сбой сервера и обрыв связи не разлогинивают.
    if (response.statusCode == 400 || response.statusCode == 401) return _endSession(sessionExpiredMessage);

    final data = _parse(response);
    final access = _expect(() => data['access'] as String);
    _access = access;
    final rotated = data['refresh'];
    if (rotated is String) {
      _refresh = rotated;
      await _save(_refreshKey, rotated);
    }
    await _save(_accessKey, access);
  }

  // --- Авторизация ---

  Future<AppUser> login(String phone, String password) async => _startSession(
    await _send('POST', '/auth/login/', body: {'phone': normalizePhone(phone), 'code': password}, auth: false),
  );

  /// Вход жителя по коду из СМС. Новый номер становится жителем сам.
  Future<AppUser> loginBySms(String phone, String code) async => _startSession(
    await _send('POST', '/auth/sms/', body: {'phone': normalizePhone(phone), 'code': code.trim()}, auth: false),
  );

  Future<AppUser> register(String phone, String password, String name) async => _startSession(
    await _send(
      'POST',
      '/auth/register/',
      body: {'phone': normalizePhone(phone), 'password': password, 'display_name': name},
      auth: false,
    ),
  );

  Future<AppUser> _startSession(dynamic data) async {
    final (user, access, refresh) = _expect(
      () =>
          (AppUser.fromJson(data['user'] as Map<String, dynamic>), data['access'] as String, data['refresh'] as String),
    );
    if (!user.isCitizen) {
      unawaited(_revoke(refresh, access));
      throw ApiException(citizenOnlyMessage, 403);
    }
    _session++;
    _access = access;
    _refresh = refresh;
    roleConfirmed = true;
    notice = null;
    await _save(_refreshKey, refresh);
    await _save(_accessKey, access);
    await _save(_roleKey, user.role);
    loggedIn.value = true;
    return user;
  }

  Future<AppUser> me() async {
    final session = _session;
    final data = await _send('GET', '/auth/me/');
    final user = _expect(() => AppUser.fromJson(data as Map<String, dynamic>));
    if (session != _session) throw ApiException(sessionExpiredMessage, 401);
    if (!user.isCitizen) {
      await logout(reason: citizenOnlyMessage);
      throw ApiException(citizenOnlyMessage, 403);
    }
    roleConfirmed = true;
    await _save(_roleKey, user.role);
    return user;
  }

  /// Локально выходим сразу, серверу сообщаем вдогонку.
  Future<void> logout({String? reason}) async {
    final access = _access;
    final refresh = _refresh;
    await _endSession(reason);
    if (refresh != null) unawaited(_revoke(refresh, access));
  }

  /// Отозвать refresh на сервере. Любая ошибка не важна.
  Future<void> _revoke(String refresh, String? access) async {
    try {
      Future<http.Response> call(String? token) =>
          _raw('POST', '/auth/logout/', body: {'refresh': refresh}, token: token, limit: attemptTimeout);
      final response = await call(null);
      if ((response.statusCode == 401 || response.statusCode == 403) && access != null) await call(access);
    } catch (_) {}
  }

  // --- Карта ---

  /// GeoJSON features внутри [bbox] = 'minLon,minLat,maxLon,maxLat'.
  Future<List<dynamic>> incidentFeatures(String bbox) async {
    final data = await _send('GET', '/incidents/', query: {'bbox': bbox});
    return _expect(() => data['features'] as List<dynamic>);
  }

  Future<List<dynamic>> alertsAt(double lat, double lon) async {
    final data = await _send('GET', '/alerts/', query: {'lat': '$lat', 'lon': '$lon'});
    return _expect(() => data as List<dynamic>);
  }

  // --- Сообщения и SOS ---

  /// Сообщить о происшествии. [incidentId] — «я тоже вижу» существующее.
  Future<void> report({
    required String category,
    required double lat,
    required double lon,
    String description = '',
    int accuracyM = 50,
    String? incidentId,
    String? photoPath,
  }) async {
    await _send(
      'POST',
      '/reports/',
      photoPath: photoPath,
      body: {
        'category': category,
        'lat': lat,
        'lon': lon,
        'description': description,
        'accuracy_m': accuracyM,
        'incident_id': ?incidentId,
      },
    );
  }

  /// SOS: скрытый сигнал ближайшим службам. Возвращает число служб, которым он ушёл.
  Future<int> sos({required double lat, required double lon, double? accuracyM}) async {
    final data = await _send(
      'POST',
      '/sos/',
      body: {
        'lat': lat,
        'lon': lon,
        'silent': false,
        'device_info': {'accuracy_m': ?accuracyM?.round()},
      },
      limit: const Duration(seconds: 30),
    );
    return _expect(() => (data['dispatches'] as List).length);
  }

  /// Состояние своего последнего SOS за сутки.
  Future<SosSignal?> mySos() async {
    final data = await _send('GET', '/sos/mine/');
    return _expect(() {
      final signal = (data as Map<String, dynamic>)['signal'];
      return signal == null ? null : SosSignal.fromJson(signal as Map<String, dynamic>);
    });
  }
}
