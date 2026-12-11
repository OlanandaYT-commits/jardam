import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api.dart';
import '../categories.dart';
import '../config.dart';
import '../location.dart';
import '../map_feed.dart';
import '../models.dart';
import '../sos.dart';
import '../widgets/alert_banners.dart';
import '../widgets/emergency.dart';
import '../widgets/motion.dart';
import '../widgets/sos_button.dart';
import '../widgets/sos_card.dart';
import 'map_buttons.dart';
import 'sheets.dart';
import '../i18n.dart';
import '../theme.dart';

class MapScreen extends StatefulWidget {
  const MapScreen({super.key, required this.api});

  final Api api;

  @override
  State<MapScreen> createState() => _MapScreenState();
}

class _MapScreenState extends State<MapScreen> with WidgetsBindingObserver, SingleTickerProviderStateMixin {
  final _map = MapController();
  late final MapFlight _flight;
  late final MapFeed _feed = MapFeed(fetchIncidents: widget.api.incidentFeatures, fetchAlerts: widget.api.alertsAt);
  late final SosController _sos = SosController(
    sendSignal: (fix) => widget.api.sos(lat: fix.lat, lon: fix.lon, accuracyM: fix.accuracyM),
    fetchStatus: widget.api.mySos,
    findLocation: locate,
  );

  LatLng? _me;
  bool _mapReady = false;

  /// Выбор места для SOS на карте, когда геопозиции нет.
  bool _picking = false;
  LatLng? _picked;

  @override
  void initState() {
    super.initState();
    _flight = MapFlight(_map, this);
    WidgetsBinding.instance.addObserver(this);
    unawaited(_feed.restore());
    unawaited(_sos.init());
    unawaited(_showMe());
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _feed.resume();
      _sos.resume();
    } else if (state != AppLifecycleState.inactive) {
      // inactive — это и диалог разрешения, на нём не останавливаемся.
      _feed.pause();
      _sos.pause();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _feed.dispose();
    _sos.dispose();
    _flight.dispose();
    _map.dispose();
    super.dispose();
  }

  Future<void> _showMe() async {
    final fix = await locate();
    if (!mounted || fix == null) return;
    setState(() => _me = LatLng(fix.lat, fix.lon));
    if (_mapReady) {
      _flight.to(center: _me, zoom: 14, animate: !MediaQuery.disableAnimationsOf(context));
      _viewChanged();
    }
  }

  void _viewChanged() {
    if (!_mapReady) return;
    final camera = _map.camera;
    final b = camera.visibleBounds;
    _feed.setView(bboxParam(west: b.west, south: b.south, east: b.east, north: b.north), _me ?? camera.center);
  }

  void _toast(String text) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
  }

  Future<void> _openReport() async {
    final sent = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      sheetAnimationStyle: sheetMotion,
      builder: (_) => ReportSheet(api: widget.api, point: _me ?? _map.camera.center, usesGps: _me != null),
    );
    if (sent == true && mounted) {
      _toast(tr('Спасибо! Сообщение передано службам.'));
      unawaited(_feed.load());
    }
  }

  void _openIncident(Incident incident) {
    showModalBottomSheet<void>(
      context: context,
      sheetAnimationStyle: sheetMotion,
      builder: (sheet) => IncidentSheet(
        incident: incident,
        onConfirm: () async {
          Navigator.pop(sheet);
          try {
            final p = _me ?? incident.point;
            await widget.api.report(
              category: incident.category,
              lat: p.latitude,
              lon: p.longitude,
              incidentId: incident.id,
            );
            if (!mounted) return;
            _toast(tr('Подтверждение отправлено'));
            unawaited(_feed.load());
          } on ApiException catch (e) {
            _toast(tr(e.message));
          }
        },
      ),
    );
  }

  void _startPicking() {
    _sos.cancel();
    setState(() {
      _picking = true;
      _picked = null;
    });
  }

  void _stopPicking() => setState(() {
    _picking = false;
    _picked = null;
  });

  void _sendPicked() {
    final point = _picked;
    if (point == null) return;
    _stopPicking();
    unawaited(_sos.send(GeoFix(point.latitude, point.longitude)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Jardam'),
        actions: [
          const ThemeButton(),
          const LanguageButton(),
          IconButton(tooltip: tr('Обновить'), onPressed: _feed.load, icon: const Icon(Icons.refresh)),
          IconButton(tooltip: tr('Выйти'), onPressed: () => widget.api.logout(), icon: const Icon(Icons.logout)),
        ],
      ),
      body: SafeArea(
        top: false,
        child: Stack(
          children: [
            ListenableBuilder(listenable: _feed, builder: (context, _) => _buildMap(context)),
            Positioned(
              left: 12,
              right: 12,
              top: 4,
              child: ListenableBuilder(listenable: _feed, builder: (context, _) => _buildNotices(context)),
            ),
            MapButtons(controller: _map),
            Positioned(left: 12, right: 12, bottom: 4, child: _buildControls(context)),
          ],
        ),
      ),
    );
  }

  Widget _buildMap(BuildContext context) {
    final dark = Theme.of(context).brightness == Brightness.dark;
    return FlutterMap(
      mapController: _map,
      options: MapOptions(
        initialCenter: _me ?? bishkek,
        initialZoom: _me == null ? 13 : 14,
        onMapReady: () {
          _mapReady = true;
          _viewChanged();
        },
        onPositionChanged: (_, _) => _viewChanged(),
        onTap: (_, point) {
          if (_picking) setState(() => _picked = point);
        },
      ),
      children: [
        TileLayer(
          urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
          userAgentPackageName: 'kg.jardam.jardam_mobile',
          tileBuilder: dark ? darkModeTileBuilder : null,
        ),
        PolygonLayer(
          polygons: [
            for (final a in _feed.alerts)
              for (final ring in a.area ?? const <List<LatLng>>[])
                Polygon(
                  points: ring,
                  color: const Color(0x105F3DC4),
                  borderColor: const Color(0xFF5F3DC4),
                  borderStrokeWidth: 1,
                ),
          ],
        ),
        CircleLayer(
          circles: [
            for (final i in _feed.incidents)
              CircleMarker(
                point: i.point,
                radius: i.circleRadiusM,
                useRadiusInMeter: true,
                color: categoryOf(i.category).color.withValues(alpha: 0.12),
                borderColor: categoryOf(i.category).color,
                borderStrokeWidth: 1,
              ),
          ],
        ),
        MarkerLayer(
          markers: [
            for (final i in _feed.incidents)
              Marker(
                point: i.point,
                width: 36,
                height: 36,
                child: PopIn(
                  child: PressScale(
                    child: GestureDetector(
                      onTap: () => _picking ? setState(() => _picked = i.point) : _openIncident(i),
                      child: CircleAvatar(
                        backgroundColor: categoryOf(i.category).color,
                        child: Icon(categoryOf(i.category).icon, color: Colors.white, size: 20),
                      ),
                    ),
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
            if (_picked != null)
              Marker(
                point: _picked!,
                width: 44,
                height: 44,
                alignment: Alignment.topCenter,
                child: PopIn(
                  key: ValueKey(_picked),
                  child: const Icon(Icons.location_on, color: Color(0xFFD6122A), size: 44),
                ),
              ),
          ],
        ),
      ],
    );
  }

  Widget _buildNotices(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final error = _feed.error;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (_feed.loading) const LinearProgressIndicator(),
        WakingNotice(waking: widget.api.waking),
        if (error != null)
          Card(
            color: scheme.errorContainer,
            child: ListTile(
              dense: true,
              leading: const Icon(Icons.wifi_off),
              title: Text(tr(error)),
              subtitle: _feed.fromCache ? Text(tr('Показаны сохранённые данные')) : null,
            ),
          ),
        AlertBanners(alerts: _feed.alerts),
      ],
    );
  }

  Widget _buildControls(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (_picking)
          AppearIn(child: _buildPicker(context))
        else ...[
          ConstrainedBox(
            constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * 0.5),
            child: SingleChildScrollView(
              child: SosCard(sos: _sos, onPickOnMap: _startPicking),
            ),
          ),
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              ListenableBuilder(
                listenable: _sos,
                builder: (context, _) =>
                    _sos.isActive || _sos.step != null ? const SizedBox.shrink() : SosButton(onFire: _sos.start),
              ),
              const Spacer(),
              PressScale(
                child: FloatingActionButton.extended(
                  onPressed: _openReport,
                  icon: const Icon(Icons.add_alert),
                  label: Text(tr('Сообщить')),
                ),
              ),
            ],
          ),
        ],
        const Align(alignment: Alignment.centerRight, child: _Attribution()),
      ],
    );
  }

  Widget _buildPicker(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(tr('Нажмите на карту, где вы'), style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 4,
              children: [
                FilledButton(onPressed: _picked == null ? null : _sendPicked, child: Text(tr('Отправить SOS сюда'))),
                const Call112Button(),
                TextButton(onPressed: _stopPicking, child: Text(tr('Отмена'))),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

/// Обязательная подпись источника карты.
class _Attribution extends StatelessWidget {
  const _Attribution();

  Future<void> _open() async {
    try {
      await launchUrl(Uri.parse('https://www.openstreetmap.org/copyright'), mode: LaunchMode.externalApplication);
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: _open,
      child: ColoredBox(
        color: Theme.of(context).colorScheme.surface.withValues(alpha: 0.8),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
          child: Text('© OpenStreetMap contributors', style: Theme.of(context).textTheme.labelSmall),
        ),
      ),
    );
  }
}
