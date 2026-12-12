import 'dart:io';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:jardam_mobile/api.dart';
import 'package:jardam_mobile/categories.dart';
import 'package:jardam_mobile/i18n.dart';
import 'package:jardam_mobile/main.dart';
import 'package:jardam_mobile/widgets/emergency.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  tearDown(() => lang.value = 'ru');

  test('У каждого текста в коде есть перевод', () {
    // Ключи в tr('…') плюс те, что лежат в константах и переводятся при показе.
    final keys = <String>{
      for (final file in Directory('lib').listSync(recursive: true).whereType<File>())
        for (final match in RegExp(r"\btr\(\s*'([^'$]+)'").allMatches(file.readAsStringSync())) match[1]!,
      for (final c in categories) c.label,
      for (final (_, label) in emergencyNumbers) label,
      citizenOnlyMessage,
      sessionExpiredMessage,
      noConnectionMessage,
      badResponseMessage,
    };
    expect(keys.difference(translations.keys.toSet()), isEmpty);
  });

  test('Перевод подставляет значения, чужой текст не трогает', () {
    lang.value = 'en';
    expect(tr('ещё {n}', {'n': 3}), '3 more');
    expect(tr('Ответ сервера'), 'Ответ сервера');
    lang.value = 'ky';
    expect(tr('Войти'), 'Кирүү');
  });

  testWidgets('Выбор языка меняет весь экран и запоминается', (tester) async {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    final api = Api(client: MockClient((_) async => http.Response('{}', 200)));
    await tester.pumpWidget(JardamApp(api: api));
    await tester.enterText(find.bySemanticsLabel('Телефон'), '0700123456');

    await tester.tap(find.byType(LanguageButton));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Кыргызча'));
    await tester.pumpAndSettle();

    expect(find.text('Код алуу'), findsOneWidget);
    expect(find.text('101 өрт өчүрүү'), findsOneWidget); // const-виджет тоже перерисован
    expect(find.text('0700123456'), findsOneWidget); // введённое не пропало
    expect(tester.takeException(), isNull);

    lang.value = 'ru';
    await loadLang('en');
    expect(lang.value, 'ky'); // сохранённый выбор важнее языка телефона
  });
}
