import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:jardam_mobile/api.dart';
import 'package:jardam_mobile/location.dart';
import 'package:jardam_mobile/main.dart';
import 'package:jardam_mobile/models.dart';
import 'package:jardam_mobile/sos.dart';
import 'package:jardam_mobile/widgets/alert_banners.dart';
import 'package:jardam_mobile/widgets/sos_button.dart';
import 'package:jardam_mobile/widgets/sos_card.dart';
import 'package:shared_preferences/shared_preferences.dart';

Widget screen(Widget child) => MaterialApp(
  home: Scaffold(body: Center(child: child)),
);

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
  });

  testWidgets('SOS срабатывает только после удержания 2 секунды', (tester) async {
    var fired = 0;
    await tester.pumpWidget(screen(SosButton(onFire: () => fired++)));
    final center = tester.getCenter(find.byType(SosButton));

    var finger = await tester.startGesture(center);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 1900));
    await finger.up();
    await tester.pumpAndSettle();
    expect(fired, 0);
    expect(find.text('Удерживайте кнопку SOS 2 секунды'), findsOneWidget);

    finger = await tester.startGesture(center);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 2100));
    expect(fired, 1);
    await finger.up();
    await tester.pumpAndSettle();
    expect(fired, 1);
  });

  testWidgets('«Убрать анимации» не сокращает удержание', (tester) async {
    tester.platformDispatcher.accessibilityFeaturesTestValue = const FakeAccessibilityFeatures(disableAnimations: true);
    addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);
    var fired = 0;
    await tester.pumpWidget(screen(SosButton(onFire: () => fired++)));

    final finger = await tester.startGesture(tester.getCenter(find.byType(SosButton)));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
    expect(fired, 0);
    await finger.up();
    await tester.pumpAndSettle();
  });

  testWidgets('Ноль служб: звонок 112 и экстренные номера', (tester) async {
    final sos = SosController(
      sendSignal: (_) async => 0,
      fetchStatus: () async => null,
      findLocation: () async => const GeoFix(42.87, 74.61),
    );
    await tester.pumpWidget(screen(SosCard(sos: sos, onPickOnMap: () {})));
    await sos.start();
    await tester.pump();

    expect(find.text('Позвонить 112'), findsOneWidget);
    for (final number in ['101 пожарные', '102 милиция', '103 скорая', '112 спасатели']) {
      expect(find.text(number), findsOneWidget);
    }
    sos.dispose();
  });

  testWidgets('Не больше двух баннеров и «ещё N»', (tester) async {
    final alerts = [
      for (var i = 1; i <= 5; i++) AlertItem(id: '$i', headline: 'Предупреждение $i', description: '', area: null),
    ];
    await tester.pumpWidget(screen(AlertBanners(alerts: alerts)));

    expect(find.text('Предупреждение 2'), findsOneWidget);
    expect(find.text('Предупреждение 3'), findsNothing);
    await tester.tap(find.text('ещё 3'));
    await tester.pumpAndSettle();
    expect(find.text('Предупреждение 5'), findsOneWidget);
  });

  testWidgets('Истёкшая сессия возвращает на вход; демо-пароля и адреса там нет', (tester) async {
    FlutterSecureStorage.setMockInitialValues({'jardam.access': 'a', 'jardam.refresh': 'r'});
    final api = Api(
      client: MockClient((request) async {
        if (request.url.path.endsWith('/health/')) return http.Response('{}', 200);
        return http.Response.bytes(utf8.encode('{"detail": "no"}'), 401);
      }),
    );
    await api.loadTokens();

    await tester.pumpWidget(JardamApp(api: api));
    await tester.pumpAndSettle();

    expect(find.text('Получить код'), findsOneWidget);
    expect(find.text(sessionExpiredMessage), findsOneWidget);
    expect(find.textContaining('0000'), findsNothing);
    expect(find.textContaining('onrender'), findsNothing);
  });

  testWidgets('Вход: номер, затем код из СМС', (tester) async {
    FlutterSecureStorage.setMockInitialValues({});
    String? path;
    final api = Api(
      client: MockClient((request) async {
        if (request.url.path.endsWith('/health/')) return http.Response('{}', 200);
        path = request.url.path;
        return http.Response.bytes(utf8.encode('{"detail": "Неверный код"}'), 401);
      }),
    );
    await tester.pumpWidget(JardamApp(api: api));
    await tester.pumpAndSettle();

    expect(find.text('Код из СМС'), findsNothing);
    await tester.enterText(find.bySemanticsLabel('Телефон'), '0700123456');
    await tester.tap(find.text('Получить код'));
    await tester.pumpAndSettle();
    expect(find.text('Код из СМС'), findsOneWidget);

    await tester.enterText(find.bySemanticsLabel('Код из СМС'), '1111');
    await tester.tap(find.text('Войти'));
    await tester.pumpAndSettle();
    expect(path, endsWith('/auth/sms/'));
    expect(find.text('Неверный код'), findsOneWidget);
  });
}
