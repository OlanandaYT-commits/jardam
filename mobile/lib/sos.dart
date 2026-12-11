import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api.dart';
import 'location.dart';
import 'models.dart';

enum SosStep { locating, sending }

enum SosProblem { location, send, limit, nobody }

/// Отправка SOS и слежение за тем, что с ним стало (как web/src/components/Sos.tsx).
/// Наряд никто не отправляет сам: ждём оператора.
class SosController extends ChangeNotifier {
  SosController({
    required this.sendSignal,
    required this.fetchStatus,
    required this.findLocation,
    this.pollEvery = const Duration(seconds: 5),
  });

  static const _dismissedKey = 'jardam.sos.dismissed';

  /// Возвращает число служб, получивших сигнал.
  final Future<int> Function(GeoFix fix) sendSignal;
  final Future<SosSignal?> Function() fetchStatus;
  final Future<GeoFix?> Function() findLocation;
  final Duration pollEvery;

  SosStep? step;
  SosProblem? problem;

  /// Последний запрос статуса не прошёл: на экране старые сведения.
  bool stale = false;

  SosSignal? _signal;
  String? _dismissed;
  GeoFix? _lastFix;
  String? _beforeSend;
  bool _knewBeforeSend = false;
  bool _statusKnown = false;
  bool _paused = false;
  bool _disposed = false;
  int _attempt = 0; // ответ геолокации после отмены не должен ничего отправить
  int _request = 0;
  Timer? _timer;

  /// Закрытый и прочитанный сигнал не показываем.
  SosSignal? get signal {
    final s = _signal;
    if (s == null || (!s.isActive && s.incidentId == _dismissed)) return null;
    return s;
  }

  bool get isActive => signal?.isActive ?? false;

  Future<void> init() async {
    try {
      _dismissed = (await SharedPreferences.getInstance()).getString(_dismissedKey);
    } catch (_) {}
    await refresh();
  }

  Future<void> refresh() async {
    if (_disposed) return;
    _timer?.cancel();
    final request = ++_request;
    try {
      final fresh = await fetchStatus();
      if (_disposed || request != _request) return;
      _signal = fresh;
      _statusKnown = true;
      stale = false;
      // Ответ на отправку потерялся, но сигнал на сервере появился.
      // Верим этому, только если знали прежний сигнал: иначе можно принять старый за новый.
      final appeared = fresh != null && fresh.isActive && fresh.incidentId != _beforeSend;
      if (problem == SosProblem.send && _knewBeforeSend && appeared) problem = null;
    } catch (_) {
      if (_disposed || request != _request) return;
      stale = true;
    }
    _schedule();
    notifyListeners();
  }

  /// Опрашиваем, пока сигнал активен (или статус ещё ни разу не получен).
  void _schedule() {
    _timer?.cancel();
    if (_paused || _disposed) return;
    if (!_statusKnown || (_signal?.isActive ?? false)) _timer = Timer(pollEvery, refresh);
  }

  void pause() {
    _paused = true;
    _timer?.cancel();
  }

  void resume() {
    if (!_paused) return;
    _paused = false;
    unawaited(refresh());
  }

  /// Кнопку удержали: узнать место и отправить.
  Future<void> start() async {
    if (step != null) return;
    final current = ++_attempt;
    problem = null;
    step = SosStep.locating;
    notifyListeners();

    GeoFix? fix;
    try {
      fix = await findLocation();
    } catch (_) {
      fix = null;
    }
    if (_disposed || current != _attempt) return;

    if (fix == null) {
      step = null;
      problem = SosProblem.location;
      notifyListeners();
      return;
    }
    await send(fix);
  }

  Future<void> send(GeoFix fix) async {
    if (step == SosStep.sending) return;
    _attempt++;
    _lastFix = fix;
    _beforeSend = _signal?.incidentId;
    _knewBeforeSend = _statusKnown;
    problem = null;
    step = SosStep.sending;
    notifyListeners();

    try {
      final services = await sendSignal(fix);
      if (_disposed) return;
      if (services == 0) problem = SosProblem.nobody;
    } on ApiException catch (e) {
      if (_disposed) return;
      problem = e.status == 429 ? SosProblem.limit : SosProblem.send;
    } catch (_) {
      if (_disposed) return;
      problem = SosProblem.send;
    }
    step = null;
    notifyListeners();
    await refresh();
  }

  Future<void> retry() {
    final fix = _lastFix;
    return fix == null ? start() : send(fix);
  }

  void cancel() {
    _attempt++;
    step = null;
    problem = null;
    notifyListeners();
  }

  Future<void> dismiss() async {
    final s = _signal;
    if (s == null) return;
    _dismissed = s.incidentId;
    notifyListeners();
    try {
      await (await SharedPreferences.getInstance()).setString(_dismissedKey, s.incidentId);
    } catch (_) {}
  }

  @override
  void dispose() {
    _disposed = true;
    _timer?.cancel();
    super.dispose();
  }
}
