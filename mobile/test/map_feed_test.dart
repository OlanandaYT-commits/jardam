import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:jardam_mobile/api.dart';
import 'package:jardam_mobile/map_feed.dart';
import 'package:latlong2/latlong.dart';
import 'package:shared_preferences/shared_preferences.dart';

Map<String, dynamic> feature(String id) => {
  'id': id,
  'geometry': {
    'coordinates': [74.6, 42.8],
  },
  'properties': {'category': 'fire', 'occurred_at': '2026-12-10T08:00:00+00:00'},
};

const point = LatLng(42.87, 74.61);

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  test('bbox: minLon,minLat,maxLon,maxLat в допустимых пределах', () {
    expect(bboxParam(west: 74.5, south: 42.8, east: 74.7, north: 42.9), '74.50000,42.80000,74.70000,42.90000');
    expect(bboxParam(west: -200, south: -95, east: 200, north: 95), '-180.00000,-90.00000,180.00000,90.00000');
  });

  testWidgets('Загрузка через 400 мс после того, как карту перестали двигать', (tester) async {
    final asked = <String>[];
    final feed = MapFeed(
      fetchIncidents: (bbox) async {
        asked.add(bbox);
        return [];
      },
      fetchAlerts: (_, _) async => [],
    );

    feed.setView('a', point);
    await tester.pump(const Duration(milliseconds: 300));
    feed.setView('b', point);
    await tester.pump(const Duration(milliseconds: 399));
    expect(asked, isEmpty);
    await tester.pump(const Duration(milliseconds: 1));
    expect(asked, ['b']);

    await tester.pump(const Duration(seconds: 15));
    expect(asked, ['b', 'b']);

    feed.pause(); // приложение в фоне
    await tester.pump(const Duration(minutes: 2));
    expect(asked, hasLength(2));

    feed.resume();
    await tester.pump();
    expect(asked, hasLength(3));
    feed.dispose();
  });

  testWidgets('Устаревший ответ отбрасывается', (tester) async {
    final answers = <String, Completer<List<dynamic>>>{};
    final feed = MapFeed(
      fetchIncidents: (bbox) => (answers[bbox] = Completer()).future,
      fetchAlerts: (_, _) async => [],
    );

    feed.setView('a', point);
    await tester.pump(const Duration(milliseconds: 400));
    feed.setView('b', point);
    await tester.pump(const Duration(milliseconds: 400));

    answers['b']!.complete([feature('new')]);
    await tester.pump();
    answers['a']!.complete([feature('old')]);
    await tester.pump();

    expect(feed.incidents.single.id, 'new');
    expect(feed.loading, isFalse);
    feed.dispose();
  });

  testWidgets('Без сети остаются сохранённые данные', (tester) async {
    final first = MapFeed(fetchIncidents: (_) async => [feature('saved')], fetchAlerts: (_, _) async => []);
    first.setView('a', point);
    await tester.pump(const Duration(milliseconds: 400));
    await tester.pump();
    first.dispose();

    final second = MapFeed(
      fetchIncidents: (_) async => throw ApiException('Нет связи'),
      fetchAlerts: (_, _) async => [],
    );
    await second.restore();
    second.setView('a', point);
    await tester.pump(const Duration(milliseconds: 400));
    await tester.pump();

    expect(second.incidents.single.id, 'saved');
    expect(second.fromCache, isTrue);
    expect(second.error, 'Нет связи');
    second.dispose();
  });
}
