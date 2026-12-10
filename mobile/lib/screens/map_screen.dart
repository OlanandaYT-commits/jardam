import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';

import '../api.dart';
import '../categories.dart';
import '../config.dart';
import '../models.dart';

class MapScreen extends StatefulWidget {
  const MapScreen({super.key, required this.onLogout});

  final VoidCallback onLogout;

  @override
  State<MapScreen> createState() => _MapScreenState();
}

class _MapScreenState extends State<MapScreen> {
  final _map = MapController();
  LatLng? _me;
  List<Incident> _incidents = [];
  List<AlertItem> _alerts = [];
  String? _error;
  Timer? _timer;

  LatLng get _center => _me ?? bishkek;

  @override
  void initState() {
    super.initState();
    _locate().then((_) => _load());
    _timer = Timer.periodic(const Duration(seconds: 15), (_) => _load());
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  /// Геопозиция. Если запретили или выключено — остаёмся в центре Бишкека.
  Future<void> _locate() async {
    try {
      if (!await Geolocator.isLocationServiceEnabled()) return;
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) permission = await Geolocator.requestPermission();
      if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) return;
      final pos = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(accuracy: LocationAccuracy.high),
      );
      setState(() => _me = LatLng(pos.latitude, pos.longitude));
      _map.move(_me!, 14);
    } catch (_) {
      // эмулятор без GPS и т. п.
    }
  }

  Future<void> _load() async {
    try {
      final c = _center;
      final results = await Future.wait([
        Api.instance.incidentsNear(c.latitude, c.longitude),
        Api.instance.alertsAt(c.latitude, c.longitude),
      ]);
      if (!mounted) return;
      setState(() {
        _incidents = results[0] as List<Incident>;
        _alerts = results[1] as List<AlertItem>;
        _error = null;
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    }
  }

  void _toast(String text) => ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));

  Future<void> _openReport() async {
    final sent = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (_) => ReportSheet(point: _me ?? _map.camera.center, usesGps: _me != null),
    );
    if (sent == true) {
      _toast('Спасибо! Сообщение передано службам.');
      _load();
    }
  }

  void _openIncident(Incident incident) {
    showModalBottomSheet<void>(
      context: context,
      builder: (_) => IncidentSheet(
        incident: incident,
        onConfirm: () async {
          Navigator.pop(context);
          try {
            final p = _me ?? incident.point;
            await Api.instance.report(
              category: incident.category,
              lat: p.latitude,
              lon: p.longitude,
              incidentId: incident.id,
            );
            _toast('Подтверждение отправлено');
            _load();
          } on ApiException catch (e) {
            _toast(e.message);
          }
        },
      ),
    );
  }

  Future<void> _sos() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Отправить SOS?'),
        content: const Text(
          'Сигнал с вашими координатами уйдёт ближайшим экстренным службам. '
          'Другие пользователи его не увидят.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Отмена')),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Colors.red),
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Отправить SOS'),
          ),
        ],
      ),
    );
    if (ok != true) return;
    await _locate();
    try {
      final c = _center;
      final count = await Api.instance.sos(lat: c.latitude, lon: c.longitude);
      _toast('SOS отправлен: служб получили сигнал — $count');
    } on ApiException catch (e) {
      _toast('SOS не отправлен: ${e.message}. Звоните 112!');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Jardam'),
        actions: [
          IconButton(tooltip: 'Обновить', onPressed: _load, icon: const Icon(Icons.refresh)),
          IconButton(tooltip: 'Выйти', onPressed: widget.onLogout, icon: const Icon(Icons.logout)),
        ],
      ),
      body: Stack(
        children: [
          FlutterMap(
            mapController: _map,
            options: MapOptions(initialCenter: _center, initialZoom: 13),
            children: [
              TileLayer(
                urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                userAgentPackageName: 'kg.jardam.mobile',
              ),
              PolygonLayer(
                polygons: [
                  for (final a in _alerts)
                    if (a.area != null)
                      Polygon(
                        points: a.area!,
                        color: const Color(0x105F3DC4),
                        borderColor: const Color(0xFF5F3DC4),
                        borderStrokeWidth: 1,
                      ),
                ],
              ),
              CircleLayer(
                circles: [
                  for (final i in _incidents)
                    CircleMarker(
                      point: i.point,
                      radius: i.publicRadiusM.toDouble(),
                      useRadiusInMeter: true,
                      color: categoryOf(i.category).color.withValues(alpha: 0.12),
                      borderColor: categoryOf(i.category).color,
                      borderStrokeWidth: 1,
                    ),
                ],
              ),
              MarkerLayer(
                markers: [
                  for (final i in _incidents)
                    Marker(
                      point: i.point,
                      width: 36,
                      height: 36,
                      child: GestureDetector(
                        onTap: () => _openIncident(i),
                        child: CircleAvatar(
                          backgroundColor: categoryOf(i.category).color,
                          child: Icon(categoryOf(i.category).icon, color: Colors.white, size: 20),
                        ),
                      ),
                    ),
                  if (_me != null)
                    Marker(
                      point: _me!,
                      width: 20,
                      height: 20,
                      child: Container(
                        decoration: BoxDecoration(
                          color: Colors.blue,
                          shape: BoxShape.circle,
                          border: Border.all(color: Colors.white, width: 3),
                        ),
                      ),
                    ),
                ],
              ),
              const SimpleAttributionWidget(source: Text('OpenStreetMap')),
            ],
          ),
          Positioned(
            left: 12,
            right: 12,
            top: 12,
            child: Column(
              children: [
                if (_error != null) _Banner(text: _error!, color: Colors.red.shade50, icon: Icons.wifi_off),
                for (final a in _alerts)
                  _Banner(text: a.headline, color: const Color(0xFFF3F0FF), icon: Icons.warning_amber),
              ],
            ),
          ),
          Positioned(left: 16, bottom: 24, child: SosButton(onPressed: _sos)),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _openReport,
        icon: const Icon(Icons.add_alert),
        label: const Text('Сообщить'),
      ),
    );
  }
}

class _Banner extends StatelessWidget {
  const _Banner({required this.text, required this.color, required this.icon});

  final String text;
  final Color color;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Card(
      color: color,
      child: ListTile(dense: true, leading: Icon(icon), title: Text(text)),
    );
  }
}

/// Большая красная кнопка. Срабатывает по долгому нажатию, чтобы не нажать случайно.
class SosButton extends StatelessWidget {
  const SosButton({super.key, required this.onPressed});

  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return Tooltip(
      message: 'Удерживайте для SOS',
      child: GestureDetector(
        onLongPress: onPressed,
        onTap: () =>
            ScaffoldMessenger.of(context)
                .showSnackBar(const SnackBar(content: Text('Удерживайте кнопку SOS, чтобы отправить сигнал'))),
        child: Container(
          width: 76,
          height: 76,
          decoration: const BoxDecoration(
            color: Colors.red,
            shape: BoxShape.circle,
            boxShadow: [BoxShadow(blurRadius: 8, color: Colors.black26)],
          ),
          alignment: Alignment.center,
          child: const Text(
            'SOS',
            style: TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.bold),
          ),
        ),
      ),
    );
  }
}

class IncidentSheet extends StatelessWidget {
  const IncidentSheet({super.key, required this.incident, required this.onConfirm});

  final Incident incident;
  final VoidCallback onConfirm;

  @override
  Widget build(BuildContext context) {
    final cat = categoryOf(incident.category);
    return Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(cat.icon, color: cat.color),
              const SizedBox(width: 8),
              Expanded(child: Text(incident.displayTitle, style: Theme.of(context).textTheme.titleLarge)),
            ],
          ),
          const SizedBox(height: 8),
          if (incident.description.isNotEmpty) Text(incident.description),
          const SizedBox(height: 8),
          Text(
            '${incident.categoryLabel} · ${incident.statusLabel} · ${timeAgo(incident.occurredAt)} · '
            'сообщений: ${incident.reportCount}',
            style: Theme.of(context).textTheme.bodySmall,
          ),
          Text('Место показано примерно (±${incident.publicRadiusM} м)', style: Theme.of(context).textTheme.bodySmall),
          const SizedBox(height: 16),
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              onPressed: onConfirm,
              icon: const Icon(Icons.visibility),
              label: const Text('Я тоже это вижу'),
            ),
          ),
        ],
      ),
    );
  }
}

class ReportSheet extends StatefulWidget {
  const ReportSheet({super.key, required this.point, required this.usesGps});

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

  Future<void> _send() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await Api.instance.report(
        category: _category,
        lat: widget.point.latitude,
        lon: widget.point.longitude,
        description: _description.text.trim(),
        accuracyM: widget.usesGps ? 30 : 500,
      );
      if (mounted) Navigator.pop(context, true);
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: EdgeInsets.fromLTRB(20, 20, 20, 20 + MediaQuery.of(context).viewInsets.bottom),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Что случилось?', style: Theme.of(context).textTheme.titleLarge),
          Text(
            widget.usesGps ? 'Место: ваша геопозиция' : 'Место: центр карты (геопозиция недоступна)',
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
                  label: Text(c.label),
                  selected: _category == c.value,
                  onSelected: (_) => setState(() => _category = c.value),
                ),
            ],
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _description,
            maxLines: 3,
            decoration: const InputDecoration(hintText: 'Описание (необязательно)', border: OutlineInputBorder()),
          ),
          if (_error != null) ...[
            const SizedBox(height: 8),
            Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
          ],
          const SizedBox(height: 16),
          SizedBox(
            width: double.infinity,
            child: FilledButton(onPressed: _busy ? null : _send, child: const Text('Отправить')),
          ),
        ],
      ),
    );
  }
}
