import 'package:flutter/material.dart';
import 'i18n.dart';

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
  Category('quake', 'Разрушения после толчков', Color(0xFF8F5B34), Icons.domain_disabled),
  Category('mudflow', 'Сель или оползень', Color(0xFF5C7C2F), Icons.landslide),
  Category('gas_leak', 'Утечка газа', Color(0xFF0C8599), Icons.gas_meter),
  Category('medical', 'Медицина', Color(0xFFE03131), Icons.medical_services),
  Category('crime_property', 'Имущественное преступление', Color(0xFF495057), Icons.local_police),
  Category('other', 'Другое', Color(0xFF868E96), Icons.report),
];

/// Сервер называет статус по-русски, поэтому переводим по коду.
String statusName(String status, String fromServer) => switch (status) {
  'new' => tr('Новое'),
  'verified' => tr('Подтверждено'),
  'in_progress' => tr('В работе'),
  'resolved' => tr('Закрыто'),
  'false_alarm' => tr('Ложный вызов'),
  _ => fromServer,
};

Category categoryOf(String value) => categories.firstWhere((c) => c.value == value, orElse: () => categories.last);

String timeAgo(DateTime t) {
  final m = DateTime.now().difference(t).inMinutes;
  if (m < 1) return tr('только что');
  if (m < 60) return tr('{n} мин назад', {'n': m});
  final h = m ~/ 60;
  if (h < 24) return tr('{n} ч назад', {'n': h});
  return '${t.day.toString().padLeft(2, '0')}.${t.month.toString().padLeft(2, '0')}';
}
