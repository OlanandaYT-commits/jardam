import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';
import '../i18n.dart';
import 'motion.dart';

/// Как EMERGENCY_NUMBERS в web/src/labels.ts.
const emergencyNumbers = [('101', 'пожарные'), ('102', 'милиция'), ('103', 'скорая'), ('112', 'спасатели')];

Future<void> callNumber(BuildContext context, String number) async {
  final messenger = ScaffoldMessenger.of(context);
  var opened = false;
  try {
    opened = await launchUrl(Uri(scheme: 'tel', path: number));
  } catch (_) {}
  if (!opened) {
    messenger.showSnackBar(
      SnackBar(content: Text(tr('Не удалось открыть телефон. Наберите {number}', {'number': number}))),
    );
  }
}

class Call112Button extends StatelessWidget {
  const Call112Button({super.key});

  @override
  Widget build(BuildContext context) => PressScale(
    child: FilledButton.icon(
      onPressed: () => callNumber(context, '112'),
      icon: const Icon(Icons.call),
      label: Text(tr('Позвонить 112')),
    ),
  );
}

class EmergencyNumbers extends StatelessWidget {
  const EmergencyNumbers({super.key});

  @override
  Widget build(BuildContext context) => Wrap(
    spacing: 8,
    runSpacing: 4,
    children: [
      for (final (number, label) in emergencyNumbers)
        PressScale(
          child: OutlinedButton(onPressed: () => callNumber(context, number), child: Text('$number ${tr(label)}')),
        ),
    ],
  );
}

/// Видна, пока бесплатный сервер просыпается.
class WakingNotice extends StatelessWidget {
  const WakingNotice({super.key, required this.waking});

  final ValueNotifier<bool> waking;

  @override
  Widget build(BuildContext context) => ValueListenableBuilder<bool>(
    valueListenable: waking,
    builder: (context, value, _) => value
        ? Card(
            child: ListTile(
              dense: true,
              leading: const SizedBox.square(dimension: 20, child: CircularProgressIndicator(strokeWidth: 2)),
              title: Text(tr('Сервер просыпается…')),
              subtitle: Text(tr('Обычно это занимает около минуты')),
            ),
          )
        : const SizedBox.shrink(),
  );
}
