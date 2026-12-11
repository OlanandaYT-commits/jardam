import 'package:flutter/material.dart';

import '../models.dart';
import '../sos.dart';
import 'emergency.dart';
import 'motion.dart';
import '../i18n.dart';

(String, String) _problemText(SosProblem problem) => switch (problem) {
  SosProblem.location => (
    tr('Не получилось узнать, где вы'),
    tr('Разрешите доступ к геолокации или отметьте место сами.'),
  ),
  SosProblem.send => (tr('Сигнал не отправлен'), tr('Нет связи или ошибка сервера. Позвоните службам.')),
  SosProblem.limit => (tr('Слишком много сигналов подряд'), tr('Подождите минуту.')),
  SosProblem.nobody => (tr('Сигнал записан, но служб рядом нет'), tr('Ни одна служба не подключена. Позвоните сами.')),
};

(String, String) _signalText(SosSignal signal) {
  final by = signal.acceptedBy;
  return switch (signal.state) {
    'sent' => (tr('Сигнал отправлен'), tr('Ждём, пока оператор его примет.')),
    'accepted' => (
      tr('Сигнал принят'),
      by != null ? tr('{name}: оператор видит ваш сигнал.', {'name': by}) : tr('Оператор видит ваш сигнал.'),
    ),
    'in_progress' => (tr('Службы работают по вашему сигналу'), by ?? ''),
    _ => (tr('Вызов закрыт'), tr('Если помощь ещё нужна, звоните 112 или отправьте SOS снова.')),
  };
}

/// Что происходит с SOS. Пустая, если показывать нечего.
class SosCard extends StatelessWidget {
  const SosCard({super.key, required this.sos, required this.onPickOnMap});

  final SosController sos;
  final VoidCallback onPickOnMap;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(listenable: sos, builder: (context, _) => _build(context));
  }

  Widget _build(BuildContext context) {
    final step = sos.step;
    final problem = sos.problem;
    final signal = sos.signal;
    if (signal == null && step == null && problem == null) return const SizedBox.shrink();

    final (title, text) = switch (step) {
      SosStep.locating => (tr('Определяем, где вы…'), tr('Разрешите доступ к геолокации, если телефон спросит.')),
      SosStep.sending => (tr('Отправляем сигнал…'), ''),
      null => problem != null ? _problemText(problem) : _signalText(signal!),
    };
    final scheme = Theme.of(context).colorScheme;
    final accepted = signal?.state == 'accepted' || signal?.state == 'in_progress';
    final color = problem != null
        ? scheme.errorContainer
        : (step == null && accepted ? scheme.primaryContainer : scheme.surfaceContainerHigh);
    final closed = step == null && problem == null && signal?.state == 'closed';
    final offline = step == null && problem == null && sos.stale && !closed;

    return AppearIn(
      child: Card(
        color: color,
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Semantics(liveRegion: true, child: Text(title, style: Theme.of(context).textTheme.titleMedium)),
              if (text.isNotEmpty) Text(text),
              if (step != null) const Padding(padding: EdgeInsets.only(top: 8), child: LinearProgressIndicator()),
              if (offline) Text(tr('Нет связи: статус мог измениться.')),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 4,
                children: [
                  if (!closed) const Call112Button(),
                  if (problem == SosProblem.location || step == SosStep.locating)
                    FilledButton.tonal(onPressed: onPickOnMap, child: Text(tr('Отметить на карте'))),
                  if (problem == SosProblem.send)
                    FilledButton.tonal(onPressed: sos.retry, child: Text(tr('Повторить'))),
                  if (problem != null || step == SosStep.locating)
                    TextButton(onPressed: sos.cancel, child: Text(problem != null ? tr('Закрыть') : tr('Отмена'))),
                  if (closed) TextButton(onPressed: sos.dismiss, child: Text(tr('Понятно'))),
                ],
              ),
              if (problem != null || offline) ...[const SizedBox(height: 8), const EmergencyNumbers()],
            ],
          ),
        ),
      ),
    );
  }
}
