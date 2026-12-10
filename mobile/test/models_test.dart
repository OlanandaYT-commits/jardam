import 'package:flutter_test/flutter_test.dart';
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
    expect(incident.displayTitle, 'Пожар');
    expect(incident.reportCount, 2);
  });

  test('AlertItem: зона из GeoJSON Polygon или null', () {
    final withArea = AlertItem.fromJson({
      'id': '1',
      'headline': 'Шторм',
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
    expect(withArea.area!.first.latitude, 42.8);
    expect(withArea.area!.first.longitude, 74.5);

    final cityWide = AlertItem.fromJson({'id': '2', 'headline': 'Всем', 'area': null});
    expect(cityWide.area, isNull);
  });
}
