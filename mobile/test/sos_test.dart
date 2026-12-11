import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:jardam_mobile/api.dart';
import 'package:jardam_mobile/location.dart';
import 'package:jardam_mobile/models.dart';
import 'package:jardam_mobile/sos.dart';
import 'package:shared_preferences/shared_preferences.dart';

class Fake {
  GeoFix? fix = const GeoFix(42.87, 74.61, 12);
  Completer<GeoFix?>? slowLocation;
  Object? sendError;
  int services = 2;
  SosSignal? status;
  bool offline = false;
  final sent = <GeoFix>[];
  int polls = 0;

  late final controller = SosController(
    sendSignal: (fix) async {
      sent.add(fix);
      if (sendError != null) throw sendError!;
      return services;
    },
    fetchStatus: () async {
      polls++;
      if (offline) throw ApiException('нет сети');
      return status;
    },
    findLocation: () => slowLocation?.future ?? Future.value(fix),
  );
}

SosSignal signal(String state, [String id = 'one']) => SosSignal(incidentId: id, state: state);

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  test('Без геопозиции ничего не отправляется: нужен выбор на карте', () async {
    final fake = Fake()..fix = null;
    await fake.controller.start();
    expect(fake.sent, isEmpty);
    expect(fake.controller.problem, SosProblem.location);
    fake.controller.dispose();
  });

  test('Отмена во время поиска места: поздний ответ ничего не шлёт', () async {
    final fake = Fake()..slowLocation = Completer();
    final started = fake.controller.start();
    fake.controller.cancel();
    fake.slowLocation!.complete(const GeoFix(1, 2));
    await started;
    expect(fake.sent, isEmpty);
    expect(fake.controller.step, isNull);
    fake.controller.dispose();
  });

  test('Ноль служб, лимит и обрыв связи различаются', () async {
    final nobody = Fake()..services = 0;
    await nobody.controller.start();
    expect(nobody.controller.problem, SosProblem.nobody);

    final limit = Fake()..sendError = ApiException('много', 429);
    await limit.controller.start();
    expect(limit.controller.problem, SosProblem.limit);

    final offline = Fake()..sendError = ApiException('нет сети');
    await offline.controller.start();
    expect(offline.controller.problem, SosProblem.send);

    for (final fake in [nobody, limit, offline]) {
      fake.controller.dispose();
    }
  });

  test('Ответ потерялся, но сигнал дошёл: ошибку убираем', () async {
    final fake = Fake()..sendError = ApiException('таймаут');
    await fake.controller.init(); // сигнала не было
    fake.status = signal('sent');
    await fake.controller.start();
    expect(fake.controller.problem, isNull);
    expect(fake.controller.isActive, isTrue);
    fake.controller.dispose();
  });

  test('Прежний статус неизвестен: старый сигнал не выдаём за новый', () async {
    final fake = Fake()
      ..sendError = ApiException('нет сети')
      ..status = signal('sent');
    await fake.controller.start();
    expect(fake.controller.problem, SosProblem.send);
    fake.controller.dispose();
  });

  testWidgets('Статус опрашивается каждые 5 с, пока сигнал активен', (tester) async {
    final fake = Fake()..status = signal('sent');
    await fake.controller.init();
    expect(fake.polls, 1);

    await tester.pump(const Duration(seconds: 5));
    expect(fake.polls, 2);

    fake.controller.pause(); // приложение в фоне
    await tester.pump(const Duration(seconds: 30));
    expect(fake.polls, 2);

    fake.controller.resume();
    await tester.pump();
    expect(fake.polls, 3);

    fake.status = signal('closed');
    await tester.pump(const Duration(seconds: 5));
    expect(fake.polls, 4);
    await tester.pump(const Duration(seconds: 30));
    expect(fake.polls, 4);

    await fake.controller.dismiss();
    expect(fake.controller.signal, isNull);
    fake.controller.dispose();
  });

  testWidgets('Обрыв связи оставляет последний статус', (tester) async {
    final fake = Fake()..status = signal('accepted');
    await fake.controller.init();
    fake.offline = true;
    await tester.pump(const Duration(seconds: 5));
    expect(fake.controller.signal!.state, 'accepted');
    expect(fake.controller.stale, isTrue);
    fake.controller.dispose();
  });
}
