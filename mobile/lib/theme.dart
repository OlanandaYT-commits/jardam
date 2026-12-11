import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'i18n.dart';

/// Темы как в вебе. «jardam» — наши цвета, светлая и тёмная — палитры Нурамира.
enum AppTheme {
  jardam('Jardam'),
  light('Светлая'),
  dark('Тёмная');

  const AppTheme(this.label);

  final String label;
}

const _key = 'jardam.theme';

final appTheme = ValueNotifier<AppTheme>(AppTheme.jardam);

Future<void> loadTheme() async {
  String? saved;
  try {
    saved = (await SharedPreferences.getInstance()).getString(_key);
  } catch (_) {}
  appTheme.value = AppTheme.values.asNameMap()[saved] ?? AppTheme.jardam;
}

Future<void> setTheme(AppTheme theme) async {
  appTheme.value = theme;
  try {
    await (await SharedPreferences.getInstance()).setString(_key, theme.name);
  } catch (_) {}
}

/// Значения из web/src/styles.css и web/src/themes.css (ветка web/themes).
typedef _Palette = ({
  Brightness brightness,
  Color seed,
  Color button,
  Color onButton,
  Color ink,
  Color inkSoft,
  Color page,
  Color paper,
  Color hover,
  Color line,
  Color bar,
  Color onBar,
});

const _palettes = <AppTheme, _Palette>{
  AppTheme.jardam: (
    brightness: Brightness.light,
    seed: Color(0xFF1767A8),
    button: Color(0xFFD1203A),
    onButton: Colors.white,
    ink: Color(0xFF10243E),
    inkSoft: Color(0xFF55657B),
    page: Color(0xFFF3F6F9),
    paper: Colors.white,
    hover: Color(0xFFEEF1F5),
    line: Color(0xFFD9E0E8),
    bar: Color(0xFF10243E),
    onBar: Colors.white,
  ),
  AppTheme.light: (
    brightness: Brightness.light,
    seed: Color(0xFFC2410C),
    button: Color(0xFFC2410C),
    onButton: Colors.white,
    ink: Color(0xFF27272A),
    inkSoft: Color(0xFF6B6761),
    page: Color(0xFFFAF8F5),
    paper: Colors.white,
    hover: Color(0xFFECE4D8),
    line: Color(0xFFE2D9CC),
    bar: Color(0xFFF3EDE4),
    onBar: Color(0xFF27272A),
  ),
  AppTheme.dark: (
    brightness: Brightness.dark,
    seed: Color(0xFFF97316),
    button: Color(0xFFF97316),
    onButton: Color(0xFF18130E),
    ink: Color(0xFFE5E7EB),
    inkSoft: Color(0xFF9CA3AF),
    page: Color(0xFF16171A),
    paper: Color(0xFF282B32),
    hover: Color(0xFF32363F),
    line: Color(0xFF383C46),
    bar: Color(0xFF1F2126),
    onBar: Color(0xFFE5E7EB),
  ),
};

ThemeData themeData(AppTheme theme) {
  final p = _palettes[theme]!;
  final scheme = ColorScheme.fromSeed(seedColor: p.seed, brightness: p.brightness).copyWith(
    primary: p.button,
    onPrimary: p.onButton,
    surface: p.paper,
    onSurface: p.ink,
    onSurfaceVariant: p.inkSoft,
    surfaceContainerLowest: p.paper,
    surfaceContainerLow: p.paper,
    surfaceContainer: p.paper,
    surfaceContainerHigh: p.hover,
    surfaceContainerHighest: p.hover,
    outlineVariant: p.line,
    // Предупреждения: янтарный баннер, как в вебе.
    tertiaryContainer: const Color(0xFFFFC02E),
    onTertiaryContainer: const Color(0xFF10243E),
  );
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    scaffoldBackgroundColor: p.page,
    appBarTheme: AppBarTheme(backgroundColor: p.bar, foregroundColor: p.onBar),
    floatingActionButtonTheme: FloatingActionButtonThemeData(backgroundColor: p.button, foregroundColor: p.onButton),
  );
}

class ThemeButton extends StatelessWidget {
  const ThemeButton({super.key});

  @override
  Widget build(BuildContext context) => PopupMenuButton<AppTheme>(
    icon: const Icon(Icons.palette_outlined),
    tooltip: tr('Тема'),
    initialValue: appTheme.value,
    onSelected: setTheme,
    itemBuilder: (_) => [for (final t in AppTheme.values) PopupMenuItem(value: t, child: Text(tr(t.label)))],
  );
}
