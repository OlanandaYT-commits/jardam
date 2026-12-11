import 'package:flutter/material.dart';

import '../models.dart';
import '../i18n.dart';
import 'motion.dart';

const maxAlertBanners = 2;

/// Не больше двух баннеров, остальные за «ещё N».
class AlertBanners extends StatelessWidget {
  const AlertBanners({super.key, required this.alerts});

  final List<AlertItem> alerts;

  void _open(BuildContext context, List<AlertItem> items) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      sheetAnimationStyle: sheetMotion,
      builder: (context) => SafeArea(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * 0.7),
          child: ListView(
            shrinkWrap: true,
            padding: const EdgeInsets.all(12),
            children: [
              for (final a in items)
                ListTile(
                  leading: const Icon(Icons.warning_amber),
                  title: Text(a.headline),
                  subtitle: a.description.isEmpty ? null : Text(a.description),
                ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final hidden = alerts.length - maxAlertBanners;
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        for (final a in alerts.take(maxAlertBanners))
          AppearIn(
            key: ValueKey(a.id),
            child: Card(
              color: scheme.tertiaryContainer,
              child: ListTile(
                dense: true,
                iconColor: scheme.onTertiaryContainer,
                textColor: scheme.onTertiaryContainer,
                leading: const Icon(Icons.warning_amber),
                title: Text(a.headline, maxLines: 2, overflow: TextOverflow.ellipsis),
                onTap: () => _open(context, [a]),
              ),
            ),
          ),
        if (hidden > 0)
          Align(
            alignment: Alignment.centerLeft,
            child: FilledButton.tonal(
              onPressed: () => _open(context, alerts),
              child: Text(tr('ещё {n}', {'n': hidden})),
            ),
          ),
      ],
    );
  }
}
