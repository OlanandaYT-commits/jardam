final _phoneLike = RegExp(r'^\+?[\d\s\-()]+$');
final _separators = RegExp(r'[\s\-()]');
final _local = RegExp(r'^0\d{9}$');

/// «0700 12-34-56» и «+996 (700) 123 456» к виду +996XXXXXXXXX.
/// То, что не похоже на номер (имя пользователя), остаётся как есть.
String normalizePhone(String input) {
  final trimmed = input.trim();
  if (!_phoneLike.hasMatch(trimmed)) return trimmed;
  final digits = trimmed.replaceAll(_separators, '');
  return _local.hasMatch(digits) ? '+996${digits.substring(1)}' : digits;
}
