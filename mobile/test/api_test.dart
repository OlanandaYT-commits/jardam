import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:jardam_mobile/api.dart';
import 'package:jardam_mobile/config.dart';
import 'package:shared_preferences/shared_preferences.dart';

http.Response json(Object body, [int status = 200]) =>
    http.Response.bytes(utf8.encode(jsonEncode(body)), status, headers: {'content-type': 'application/json'});

Map<String, dynamic> user(String role) => {'id': 1, 'username': 'u', 'role': role};

/// Сервер-заглушка. `/health/` отвечает сам, остальное — [handle].
class Server {
  Server(this.handle);

  final FutureOr<http.Response> Function(http.Request request) handle;
  final calls = <String>[];

  Api api() => Api(
    client: MockClient((request) async {
      final path = request.url.path.replaceFirst('/api/v1', '');
      if (path == '/health/') return json({'status': 'ok'});
      calls.add(path);
      return handle(request);
    }),
    baseUrl: 'http://test',
    retryDelay: Duration.zero,
  );

  int count(String path) => calls.where((c) => c == path).length;
}

Future<Api> loggedIn(Server server) async {
  FlutterSecureStorage.setMockInitialValues({'jardam.access': 'old', 'jardam.refresh': 'r1', 'jardam.role': 'citizen'});
  final api = server.api();
  await api.loadTokens();
  return api;
}

/// access 'old' протух, 'new' принимается.
http.Response expiring(http.Request request) {
  if (request.url.path.endsWith('/auth/refresh/')) return json({'access': 'new'});
  if (request.headers['Authorization'] != 'Bearer new') return json({'detail': 'expired'}, 401);
  return json({'signal': null});
}

void main() {
  const storage = FlutterSecureStorage();

  setUp(() {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
  });

  test('По умолчанию живой сервер', () {
    expect(apiUrl, 'https://jardam-r8nu.onrender.com');
  });

  test('Токены переезжают из SharedPreferences в защищённое хранилище', () async {
    SharedPreferences.setMockInitialValues({'jardam.access': 'a', 'jardam.refresh': 'r'});
    final api = Server((_) => json({})).api();
    await api.loadTokens();

    expect(api.loggedIn.value, isTrue);
    expect(api.roleConfirmed, isFalse, reason: 'роль старого токена ещё не проверена');
    expect(await storage.read(key: 'jardam.access'), 'a');
    expect(await storage.read(key: 'jardam.refresh'), 'r');
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getKeys(), isEmpty);
  });

  test('Параллельные 401 обновляют access один раз', () async {
    final server = Server(expiring);
    final api = await loggedIn(server);

    await Future.wait([api.mySos(), api.mySos(), api.mySos()]);

    expect(server.count('/auth/refresh/'), 1);
    expect(server.count('/sos/mine/'), 6);
    expect(await storage.read(key: 'jardam.access'), 'new');
    expect(api.loggedIn.value, isTrue);
  });

  test('Новый refresh из ответа сохраняется', () async {
    final server = Server((request) {
      if (request.url.path.endsWith('/auth/refresh/')) return json({'access': 'new', 'refresh': 'r2'});
      return expiring(request);
    });
    final api = await loggedIn(server);
    await api.mySos();
    expect(await storage.read(key: 'jardam.refresh'), 'r2');
  });

  test('Refresh отклонён: сессия кончилась', () async {
    final server = Server((_) => json({'detail': 'нет'}, 401));
    final api = await loggedIn(server);

    await expectLater(api.mySos(), throwsA(isA<ApiException>()));

    expect(api.loggedIn.value, isFalse);
    expect(api.notice, sessionExpiredMessage);
    expect(await storage.read(key: 'jardam.refresh'), isNull);
  });

  test('Сбой сервера при обновлении не разлогинивает', () async {
    final server = Server((request) {
      if (request.url.path.endsWith('/auth/refresh/')) return http.Response('<html>oops</html>', 500);
      return json({'detail': 'expired'}, 401);
    });
    final api = await loggedIn(server);

    await expectLater(api.mySos(), throwsA(isA<ApiException>()));
    expect(api.loggedIn.value, isTrue);
  });

  test('Не-JSON ответ даёт ApiException, а не падение', () async {
    for (final status in [200, 404, 502]) {
      final api = await loggedIn(Server((_) => http.Response('<html>Bad Gateway</html>', status)));
      await expectLater(api.mySos(), throwsA(isA<ApiException>()));
    }
    final api = await loggedIn(Server((_) => json(['не то'])));
    await expectLater(api.me(), throwsA(isA<ApiException>()));
  });

  test('Зависший запрос обрывается по таймауту', () async {
    FlutterSecureStorage.setMockInitialValues({});
    final api = Api(
      client: MockClient((request) {
        if (request.url.path.endsWith('/health/')) return Future.value(json({}));
        return Completer<http.Response>().future;
      }),
      timeout: const Duration(milliseconds: 20),
    );
    await expectLater(api.alertsAt(0, 0), throwsA(isA<ApiException>()));
  });

  test('Спящий сервер: повторяем /health/, потом шлём запрос один раз', () async {
    var health = 0, sos = 0;
    final seen = <bool>[];
    late final Api api;
    api = Api(
      client: MockClient((request) async {
        if (request.url.path.endsWith('/health/')) {
          return ++health < 3 ? http.Response('starting', 503) : json({});
        }
        sos++;
        return json({
          'dispatches': [1, 2],
        });
      }),
      retryDelay: Duration.zero,
    );
    api.waking.addListener(() => seen.add(api.waking.value));

    expect(await api.sos(lat: 1, lon: 2), 2);
    expect(health, 3);
    expect(sos, 1);
    expect(seen, [true, false]);
  });

  test('Без сети не ждём минуту', () async {
    var attempts = 0;
    final api = Api(
      client: MockClient((_) {
        attempts++;
        throw http.ClientException('offline');
      }),
      retryDelay: Duration.zero,
    );
    await expectLater(api.sos(lat: 1, lon: 2), throwsA(isA<ApiException>()));
    expect(attempts, 3);
  });

  test('Вход жителя: телефон нормализуется, токены в защищённом хранилище', () async {
    late Map<String, dynamic> sent;
    final server = Server((request) {
      sent = jsonDecode(request.body) as Map<String, dynamic>;
      return json({'user': user('citizen'), 'access': 'a', 'refresh': 'r'});
    });
    final api = server.api();

    await api.login('0700 12-34-56', 'пароль');

    expect(sent['phone'], '+996700123456');
    expect(api.loggedIn.value, isTrue);
    expect(await storage.read(key: 'jardam.access'), 'a');
  });

  test('Вход по коду из СМС шлёт номер и код на /auth/sms/', () async {
    late Map<String, dynamic> sent;
    final server = Server((request) {
      sent = jsonDecode(request.body) as Map<String, dynamic>;
      return json({'user': user('citizen'), 'access': 'a', 'refresh': 'r'});
    });
    final api = server.api();

    await api.loginBySms('0700 12-34-56', '0000');

    expect(sent, {'phone': '+996700123456', 'code': '0000'});
    expect(server.count('/auth/sms/'), 1);
    expect(api.loggedIn.value, isTrue);
  });

  test('Службе вход закрыт', () async {
    final server = Server((request) => json({'user': user('agency'), 'access': 'a', 'refresh': 'r'}));
    final api = server.api();

    await expectLater(
      api.login('112', 'x'),
      throwsA(isA<ApiException>().having((e) => e.message, 'message', citizenOnlyMessage)),
    );
    expect(api.loggedIn.value, isFalse);
    expect(await storage.read(key: 'jardam.access'), isNull);
    await pumpEventQueue();
    expect(server.count('/auth/logout/'), 1);
  });

  test('Сохранённый токен службы: me() выходит', () async {
    final server = Server((_) => json(user('admin')));
    final api = await loggedIn(server);

    await expectLater(api.me(), throwsA(isA<ApiException>()));
    expect(api.loggedIn.value, isFalse);
    expect(api.notice, citizenOnlyMessage);
  });

  test('Выход шлёт refresh на /auth/logout/ и не боится ошибки', () async {
    String? body;
    final server = Server((request) {
      body = request.body;
      return http.Response('Not Found', 404);
    });
    final api = await loggedIn(server);
    (await SharedPreferences.getInstance()).setString(mapCacheKey, '{}');

    await api.logout();
    await pumpEventQueue();

    expect(server.calls, ['/auth/logout/']);
    expect(jsonDecode(body!), {'refresh': 'r1'});
    expect(api.loggedIn.value, isFalse);
    expect(await storage.read(key: 'jardam.access'), isNull);
    expect((await SharedPreferences.getInstance()).getString(mapCacheKey), isNull);
  });

  test('Сообщение с фото уходит как multipart с полем photo', () async {
    final dir = Directory.systemTemp.createTempSync();
    addTearDown(() => dir.deleteSync(recursive: true));
    final file = File('${dir.path}/x.jpg')..writeAsBytesSync([1, 2, 3]);
    http.Request? seen;
    final server = Server((request) {
      seen = request;
      return json({}, 201);
    });
    final api = await loggedIn(server);
    await api.report(category: 'fire', lat: 42.8, lon: 74.6, photoPath: file.path);
    await api.report(category: 'fire', lat: 42.8, lon: 74.6);

    expect(server.count('/reports/'), 2);
    expect(seen!.headers['Content-Type'], 'application/json', reason: 'без фото остаётся JSON');
  });

  test('Фото: тело multipart содержит файл', () async {
    final dir = Directory.systemTemp.createTempSync();
    addTearDown(() => dir.deleteSync(recursive: true));
    final file = File('${dir.path}/x.jpg')..writeAsBytesSync([1, 2, 3]);
    String? type;
    String? body;
    final server = Server((request) {
      type = request.headers['content-type'];
      body = latin1.decode(request.bodyBytes);
      return json({}, 201);
    });
    final api = await loggedIn(server);
    await api.report(category: 'fire', lat: 42.8, lon: 74.6, photoPath: file.path);

    expect(type, startsWith('multipart/form-data'));
    expect(body, contains('name="photo"'));
    expect(body, contains('name="category"'));
  });
}
