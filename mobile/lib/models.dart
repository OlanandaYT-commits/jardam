import 'package:latlong2/latlong.dart';

class AppUser {
  AppUser({required this.id, required this.username, required this.role, this.name = ''});

  final int id;
  final String username;
  final String role;
  final String name;

  factory AppUser.fromJson(Map<String, dynamic> json) => AppUser(
    id: json['id'] as int,
    username: json['username'] as String? ?? '',
    role: json['role'] as String? ?? 'citizen',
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

  String get displayTitle => title.isNotEmpty ? title : categoryLabel;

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
  final List<LatLng>? area;

  factory AlertItem.fromJson(Map<String, dynamic> json) {
    List<LatLng>? area;
    final geo = json['area'];
    if (geo is Map<String, dynamic>) {
      final ring = (geo['coordinates'] as List).first as List;
      area = ring.map((c) => LatLng((c[1] as num).toDouble(), (c[0] as num).toDouble())).toList();
    }
    return AlertItem(
      id: json['id'] as String,
      headline: json['headline'] as String? ?? '',
      description: json['description'] as String? ?? '',
      area: area,
    );
  }
}
