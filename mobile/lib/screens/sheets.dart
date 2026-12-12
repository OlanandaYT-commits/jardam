import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:latlong2/latlong.dart';

import '../api.dart';
import '../categories.dart';
import '../models.dart';
import '../i18n.dart';
import '../widgets/motion.dart';

class IncidentSheet extends StatelessWidget {
  const IncidentSheet({super.key, required this.incident, required this.onConfirm});

  final Incident incident;
  final VoidCallback onConfirm;

  @override
  Widget build(BuildContext context) {
    final category = categoryOf(incident.category);
    // Незнакомую приложению категорию называем так, как назвал сервер.
    final label = category.value == incident.category || incident.categoryLabel.isEmpty
        ? tr(category.label)
        : incident.categoryLabel;
    final small = Theme.of(context).textTheme.bodySmall;
    return SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(category.icon, color: category.color),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    incident.title.isNotEmpty ? incident.title : label,
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            if (incident.description.isNotEmpty) Text(incident.description),
            const SizedBox(height: 8),
            Text(
              '$label · ${statusName(incident.status, incident.statusLabel)} · ${timeAgo(incident.occurredAt)} · '
              '${tr('сообщений: {n}', {'n': incident.reportCount})}',
              style: small,
            ),
            Text(tr('Место показано примерно (±{n} м)', {'n': incident.circleRadiusM.round()}), style: small),
            const SizedBox(height: 16),
            SizedBox(
              width: double.infinity,
              child: OutlinedButton.icon(
                onPressed: onConfirm,
                icon: const Icon(Icons.visibility),
                label: Text(tr('Я тоже это вижу')),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class ReportSheet extends StatefulWidget {
  const ReportSheet({super.key, required this.api, required this.point, required this.usesGps});

  final Api api;
  final LatLng point;
  final bool usesGps;

  @override
  State<ReportSheet> createState() => _ReportSheetState();
}

class _ReportSheetState extends State<ReportSheet> {
  String _category = categories.first.value;
  final _description = TextEditingController();
  bool _busy = false;
  String? _error;
  String? _photoPath;

  Future<void> _pick(ImageSource source) async {
    try {
      final file = await ImagePicker().pickImage(source: source, maxWidth: 1600, imageQuality: 85);
      if (file != null && mounted) setState(() => _photoPath = file.path);
    } catch (_) {
      if (mounted) setState(() => _error = 'Не удалось получить фото');
    }
  }

  Future<void> _send() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await widget.api.report(
        category: _category,
        lat: widget.point.latitude,
        lon: widget.point.longitude,
        description: _description.text.trim(),
        accuracyM: widget.usesGps ? 30 : 500,
        photoPath: _photoPath,
      );
      if (mounted) Navigator.pop(context, true);
    } on ApiException catch (e) {
      if (mounted) {
        setState(() {
          _busy = false;
          _error = e.message;
        });
      }
    }
  }

  @override
  void dispose() {
    _description.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(20, 20, 20, 20 + MediaQuery.viewInsetsOf(context).bottom),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(tr('Что случилось?'), style: Theme.of(context).textTheme.titleLarge),
          Text(
            widget.usesGps ? tr('Место: ваша геопозиция') : tr('Место: центр карты (геопозиция недоступна)'),
            style: Theme.of(context).textTheme.bodySmall,
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final c in categories)
                ChoiceChip(
                  avatar: Icon(c.icon, size: 18, color: c.color),
                  label: Text(tr(c.label)),
                  selected: _category == c.value,
                  onSelected: (_) => setState(() => _category = c.value),
                ),
            ],
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _description,
            maxLines: 3,
            decoration: InputDecoration(hintText: tr('Описание (необязательно)'), border: const OutlineInputBorder()),
          ),
          const SizedBox(height: 8),
          if (_photoPath != null)
            Stack(
              alignment: Alignment.topRight,
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: Image.file(File(_photoPath!), height: 140, width: double.infinity, fit: BoxFit.cover),
                ),
                IconButton.filledTonal(
                  tooltip: tr('Убрать фото'),
                  icon: const Icon(Icons.close),
                  onPressed: _busy ? null : () => setState(() => _photoPath = null),
                ),
              ],
            )
          else
            Row(
              children: [
                OutlinedButton.icon(
                  onPressed: _busy ? null : () => _pick(ImageSource.camera),
                  icon: const Icon(Icons.photo_camera_outlined),
                  label: Text(tr('Снять')),
                ),
                const SizedBox(width: 8),
                OutlinedButton.icon(
                  onPressed: _busy ? null : () => _pick(ImageSource.gallery),
                  icon: const Icon(Icons.photo_library_outlined),
                  label: Text(tr('Из галереи')),
                ),
              ],
            ),
          Text(tr('Фото увидят только службы.'), style: Theme.of(context).textTheme.bodySmall),
          if (_error != null) ...[
            const SizedBox(height: 8),
            Text(tr(_error!), style: TextStyle(color: Theme.of(context).colorScheme.error)),
          ],
          if (_busy) const Padding(padding: EdgeInsets.only(top: 8), child: LinearProgressIndicator()),
          const SizedBox(height: 16),
          PressScale(
            child: SizedBox(
              width: double.infinity,
              child: FilledButton(onPressed: _busy ? null : _send, child: Text(tr('Отправить'))),
            ),
          ),
        ],
      ),
    );
  }
}
