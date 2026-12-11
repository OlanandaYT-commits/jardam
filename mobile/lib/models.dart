import 'dart:math';

import 'package:latlong2/latlong.dart';

class AppUser {
  AppUser({required this.id, required this.username, required this.role, this.name = ''});

  final int id;
  final String username;
  final String role;
  final String name;

  bool get isCitizen => role == 'citizen';

  factory AppUser.fromJson(Map<String, dynamic> json) => AppUser(
    id: json['id'] as int,
    username: json['username'] as String? ?? '',
    role: json['role'] as String? ?? '',
    name: json['first_name'] as String? ?? '',
  );
}

/// Инцидент из GeoJSON Feature. Для гражданина точка уже сдвинута сервером.
class Incident {
  Incident({
    required this.id,
    required this.point,
    required this.category,
    required this.categoryLabel,
    required this.title,
    required this.description,
    required this.status,
    required this.statusLabel,
    required this.severity,
    required this.reportCount,
    required this.publicRadiusM,
    required this.occurredAt,
  });

  final String id;
  final LatLng point;
  final String category;
  final String categoryLabel;
  final String title;
  final String description;
  final String status;
  final String statusLabel;
  final int severity;
  final int reportCount;
  final int publicRadiusM;
  final DateTime occurredAt;

  /// Круг «событие где-то здесь», метры. Меньше 50 м не рисуем.
  double get circleRadiusM => max(50, publicRadiusM).toDouble();

  factory Incident.fromFeature(Map<String, dynamic> f) {
    final coords = (f['geometry']['coordinates'] as List).cast<num>();
    final p = f['properties'] as Map<String, dynamic>;
    return Incident(
      id: f['id'] as String,
      point: LatLng(coords[1].toDouble(), coords[0].toDouble()), // GeoJSON: [lon, lat]
      category: p['category'] as String,
      categoryLabel: p['category_label'] as String? ?? '',
      title: p['title'] as String? ?? '',
      description: p['description'] as String? ?? '',
      status: p['status'] as String? ?? '',
      statusLabel: p['status_label'] as String? ?? '',
      severity: (p['severity'] as num?)?.toInt() ?? 2,
      reportCount: (p['report_count'] as num?)?.toInt() ?? 1,
      publicRadiusM: (p['public_radius_m'] as num?)?.toInt() ?? 300,
      occurredAt: DateTime.parse(p['occurred_at'] as String).toLocal(),
    );
  }
}

class AlertItem {
  AlertItem({required this.id, required this.headline, required this.description, required this.area});

  final String id;
  final String headline;
  final String description;
  /// Внешние границы зоны: по кольцу на каждую часть (часть районов состоит из двух кусков).
  final List<List<LatLng>>? area;

  factory AlertItem.fromJson(Map<String, dynamic> json) {
    List<List<LatLng>>? area;
    final geo = json['area'];
    if (geo is Map<String, dynamic>) {
      final coordinates = geo['coordinates'] as List;
      final polygons = geo['type'] == 'MultiPolygon' ? coordinates : [coordinates];
      area = [
        for (final polygon in polygons)
          [for (final c in (polygon as List).first as List) LatLng((c[1] as num).toDouble(), (c[0] as num).toDouble())],
      ];
    }
    return AlertItem(
      id: json['id'] as String,
      headline: json['headline'] as String? ?? '',
      description: json['description'] as String? ?? '',
      area: area,
    );
  }
}

/// Одна испорченная запись не должна прятать остальные.
List<T> _parseEach<T>(List<dynamic> items, T Function(Map<String, dynamic>) parse) {
  final result = <T>[];
  for (final item in items) {
    try {
      result.add(parse(item as Map<String, dynamic>));
    } catch (_) {}
  }
  return result;
}

List<Incident> parseIncidents(List<dynamic> features) => _parseEach(features, Incident.fromFeature);

List<AlertItem> parseAlerts(List<dynamic> items) => _parseEach(items, AlertItem.fromJson);

/// Что автор SOS знает о своём сигнале (`/sos/mine/`).
class SosSignal {
  SosSignal({required this.incidentId, required this.state, this.acceptedBy});

  final String incidentId;

  /// sent | accepted | in_progress | closed
  final String state;
  final String? acceptedBy;

  bool get isActive => state != 'closed';

  factory SosSignal.fromJson(Map<String, dynamic> json) => SosSignal(
    incidentId: json['incident_id'] as String,
    state: json['state'] as String,
    acceptedBy: json['accepted_by'] as String?,
  );
}
