import 'package:flutter/material.dart';

class Category {
  const Category(this.value, this.label, this.color, this.icon);

  final String value;
  final String label;
  final Color color;
  final IconData icon;
}

/// Что гражданин может сообщить. Названия и цвета как в web/src/labels.ts.
/// SOS — отдельная кнопка, скрытые категории не показываем.
const categories = [
  Category('fire', 'Пожар', Color(0xFFD9480F), Icons.local_fire_department),
  Category('flood', 'Подтопление', Color(0xFF1C7ED6), Icons.water),
  Category('accident', 'ДТП', Color(0xFFF59F00), Icons.car_crash),
  Category('storm', 'Ураган', Color(0xFF5F3DC4), Icons.storm),
  Category('medical', 'Медицина', Color(0xFFE03131), Icons.medical_services),
  Category('crime_property', 'Имущественное преступление', Color(0xFF495057), Icons.local_police),
  Category('other', 'Другое', Color(0xFF868E96), Icons.report),
];

Category categoryOf(String value) => categories.firstWhere((c) => c.value == value, orElse: () => categories.last);

String timeAgo(DateTime t) {
  final m = DateTime.now().difference(t).inMinutes;
  if (m < 1) return 'только что';
  if (m < 60) return '$m мин назад';
  final h = m ~/ 60;
  if (h < 24) return '$h ч назад';
  return '${t.day.toString().padLeft(2, '0')}.${t.month.toString().padLeft(2, '0')}';
}
