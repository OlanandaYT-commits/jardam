import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:jardam_mobile/categories.dart';
import 'package:jardam_mobile/models.dart';

void main() {
  test('Incident из GeoJSON: порядок координат [lon, lat]', () {
    final incident = Incident.fromFeature({
      'type': 'Feature',
      'id': 'abc',
      'geometry': {
        'type': 'Point',
        'coordinates': [74.6122, 42.8746],
      },
      'properties': {
        'category': 'fire',
        'category_label': 'Пожар',
        'title': '',
        'description': 'дым',
        'status': 'new',
        'status_label': 'Новое',
        'severity': 3,
        'report_count': 2,
        'public_radius_m': 300,
        'occurred_at': '2026-12-10T08:00:00+00:00',
      },
    });
    expect(incident.point.latitude, 42.8746);
    expect(incident.point.longitude, 74.6122);
    expect(incident.circleRadiusM, 300);
    expect(incident.reportCount, 2);
  });

  test('AlertItem: зона из GeoJSON Polygon или null', () {
    final withArea = AlertItem.fromJson({
      'id': '1',
      'headline': 'Мороз',
      'description': '',
      'area': {
        'type': 'Polygon',
        'coordinates': [
          [
            [74.5, 42.8],
            [74.7, 42.8],
            [74.7, 42.9],
            [74.5, 42.8],
          ],
        ],
      },
    });
    expect(withArea.area!.single.first.latitude, 42.8);
    expect(withArea.area!.single.first.longitude, 74.5);

    final cityWide = AlertItem.fromJson({'id': '2', 'headline': 'Всем', 'area': null});
    expect(cityWide.area, isNull);
  });

  test('AlertItem: у района из двух частей (MultiPolygon) две зоны', () {
    List<List<List<double>>> part(double lon) => [
      [
        [lon, 42.8],
        [lon + 0.1, 42.8],
        [lon + 0.1, 42.9],
        [lon, 42.8],
      ],
    ];
    final alert = AlertItem.fromJson({
      'id': '3',
      'headline': 'Подземные толчки',
      'area': {
        'type': 'MultiPolygon',
        'coordinates': [part(74.5), part(74.7)],
      },
    });
    expect(alert.area!.length, 2);
    expect(alert.area![1].first.longitude, 74.7);
  });

  test('Круг не меньше 50 м, испорченная запись не прячет остальные', () {
    Map<String, dynamic> feature(String id, int radius) => {
      'id': id,
      'geometry': {
        'coordinates': [74.6, 42.8],
      },
      'properties': {'category': 'fire', 'public_radius_m': radius, 'occurred_at': '2026-12-10T08:00:00+00:00'},
    };
    final parsed = parseIncidents([feature('a', 0), 'мусор', feature('b', 120)]);
    expect(parsed.map((i) => i.circleRadiusM), [50, 120]);
  });

  test('SosSignal из /sos/mine/', () {
    final signal = SosSignal.fromJson({'incident_id': 'x', 'state': 'accepted', 'accepted_by': 'МЧС'});
    expect(signal.isActive, isTrue);
    expect(SosSignal.fromJson({'incident_id': 'x', 'state': 'closed'}).isActive, isFalse);
  });

  test('Названия категорий как в web/src/labels.ts', () {
    final labels = File('../web/src/labels.ts').readAsStringSync();
    for (final c in categories) {
      expect(labels, contains('["${c.value}", "${c.label}"]'));
    }
  });
}
