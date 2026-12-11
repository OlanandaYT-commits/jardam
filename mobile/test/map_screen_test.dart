import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:jardam_mobile/api.dart';
import 'package:jardam_mobile/screens/map_screen.dart';
import 'package:jardam_mobile/widgets/sos_button.dart';
import 'package:shared_preferences/shared_preferences.dart';

http.Response json(Object body) => http.Response.bytes(utf8.encode(jsonEncode(body)), 200);

void main() {
  testWidgets('Карта на маленьком экране: bbox, SOS без геопозиции через выбор точки, фон', (tester) async {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({'jardam.access': 'a', 'jardam.role': 'citizen'});
    tester.view.physicalSize = const Size(360, 640);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    // Служба геолокации выключена.
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      const MethodChannel('flutter.baseflow.com/geolocator'),
      (call) async => false,
    );

    final calls = <http.Request>[];
    final api = Api(
      client: MockClient((request) async {
        calls.add(request);
        final path = request.url.path;
        if (path.endsWith('/incidents/')) return json({'type': 'FeatureCollection', 'features': []});
        if (path.endsWith('/alerts/')) {
          return json([
            for (var i = 0; i < 4; i++) {'id': '$i', 'headline': 'Очень длинное предупреждение о паводке номер $i'},
          ]);
        }
        if (path.endsWith('/sos/mine/')) return json({'signal': null});
        if (path.endsWith('/sos/')) return json({'dispatches': []});
        return json({});
      }),
    );
    await api.loadTokens();
    int count(String path) => calls.where((c) => c.url.path.endsWith(path)).length;

    await tester.pumpWidget(
      MaterialApp(
        theme: ThemeData(brightness: Brightness.dark),
        home: MapScreen(api: api),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
    await tester.pump();

    expect(count('/incidents/'), 1);
    final bbox = calls.firstWhere((c) => c.url.path.endsWith('/incidents/')).url.queryParameters['bbox']!;
    expect(bbox.split(','), hasLength(4));
    expect(find.text('ещё 2'), findsOneWidget);
    expect(find.text('© OpenStreetMap contributors'), findsOneWidget);

    // Геопозиции в тесте нет: центр города молча не отправляется.
    final finger = await tester.startGesture(tester.getCenter(find.byType(SosButton)));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 2100));
    await finger.up();
    await tester.pump(const Duration(milliseconds: 100));
    expect(count('/sos/'), 0);
    expect(find.text('Не получилось узнать, где вы'), findsOneWidget);

    await tester.tap(find.text('Отметить на карте'));
    await tester.pump();
    await tester.tapAt(tester.getCenter(find.byType(FlutterMap)));
    await tester.pump(const Duration(milliseconds: 500));
    await tester.tap(find.text('Отправить SOS сюда'));
    await tester.pump(const Duration(milliseconds: 100));
    await tester.pump();

    expect(count('/sos/'), 1);
    expect(find.text('Сигнал записан, но служб рядом нет'), findsOneWidget);

    // В фоне опроса нет.
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
    final before = calls.length;
    await tester.pump(const Duration(minutes: 1));
    expect(calls.length, before);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pump(const Duration(milliseconds: 500));
    expect(count('/incidents/'), 2);

    await tester.pumpWidget(const SizedBox());
  });
}
