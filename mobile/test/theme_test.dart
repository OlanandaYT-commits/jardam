import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:jardam_mobile/api.dart';
import 'package:jardam_mobile/i18n.dart';
import 'package:jardam_mobile/main.dart';
import 'package:jardam_mobile/screens/map_buttons.dart';
import 'package:jardam_mobile/theme.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    appTheme.value = AppTheme.jardam;
  });
  tearDown(() => lang.value = 'ru');

  test('По умолчанию и при незнакомом значении — тема Jardam', () async {
    await loadTheme();
    expect(appTheme.value, AppTheme.jardam);

    SharedPreferences.setMockInitialValues({'jardam.theme': 'neon'});
    await loadTheme();
    expect(appTheme.value, AppTheme.jardam);
  });

  test('Выбор темы запоминается', () async {
    await setTheme(AppTheme.dark);
    appTheme.value = AppTheme.jardam;
    await loadTheme();
    expect(appTheme.value, AppTheme.dark);
  });

  test('Цвета тем как в вебе', () {
    expect(themeData(AppTheme.jardam).appBarTheme.backgroundColor, const Color(0xFF10243E));
    expect(themeData(AppTheme.light).colorScheme.primary, const Color(0xFFC2410C));
    expect(themeData(AppTheme.dark).colorScheme.primary, const Color(0xFFF97316));
    expect(themeData(AppTheme.dark).brightness, Brightness.dark);
    // Предупреждение янтарное во всех темах.
    for (final t in AppTheme.values) {
      expect(themeData(t).colorScheme.tertiaryContainer, const Color(0xFFFFC02E));
    }
  });

  testWidgets('Выбор темы меняет экран сразу и не стирает введённое', (tester) async {
    final api = Api(client: MockClient((_) async => http.Response('{}', 200)));
    await tester.pumpWidget(JardamApp(api: api));
    await tester.enterText(find.bySemanticsLabel('Телефон'), '0700123456');

    await tester.tap(find.byType(ThemeButton));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Тёмная'));
    await tester.pumpAndSettle();

    expect(Theme.of(tester.element(find.byType(ThemeButton))).brightness, Brightness.dark);
    expect(find.text('0700123456'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Кнопки карты берут цвета темы и переводятся', (tester) async {
    lang.value = 'en';
    final controller = MapController();
    addTearDown(controller.dispose);
    await tester.pumpWidget(
      MaterialApp(
        theme: themeData(AppTheme.dark),
        home: Scaffold(body: MapButtons(controller: controller)),
      ),
    );

    expect(find.byTooltip('My location'), findsOneWidget);
    expect(find.byTooltip('Face north'), findsOneWidget);
    // Подложка кнопки — Material с тенью; у IconButton внутри свой, прозрачный.
    final material = tester.widget<Material>(
      find.ancestor(
        of: find.byTooltip('My location'),
        matching: find.byWidgetPredicate((w) => w is Material && w.elevation == 3),
      ),
    );
    expect(material.color, themeData(AppTheme.dark).colorScheme.surface);
  });
}
