import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';

import '../i18n.dart';
import '../widgets/motion.dart';

class MapButtons extends StatefulWidget {
  final MapController controller;

  const MapButtons({super.key, required this.controller});

  @override
  State<MapButtons> createState() => _MapButtonsState();
}

class _MapButtonsState extends State<MapButtons> with SingleTickerProviderStateMixin {
  late final MapFlight _flight;

  MapController get controller => widget.controller;

  @override
  void initState() {
    super.initState();
    _flight = MapFlight(controller, this);
  }

  @override
  void dispose() {
    _flight.dispose();
    super.dispose();
  }

  Future<void> _goToMe(BuildContext context) async {
    final messenger = ScaffoldMessenger.of(context);
    void show(String text) => messenger.showSnackBar(SnackBar(content: Text(text)));

    try {
      if (!await Geolocator.isLocationServiceEnabled()) {
        show(tr('Включите геолокацию на телефоне'));
        return;
      }
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) {
        show(tr('Нет доступа к геолокации'));
        return;
      }
      final position = await Geolocator.getCurrentPosition();
      if (!context.mounted) return;
      _flight.to(
        center: LatLng(position.latitude, position.longitude),
        zoom: 15,
        animate: !MediaQuery.disableAnimationsOf(context),
      );
    } catch (e) {
      show(tr('Не удалось определить местоположение'));
    }
  }

  Widget _button(
    BuildContext context, {
    required String tooltip,
    required Widget icon,
    required VoidCallback onPressed,
  }) {
    final scheme = Theme.of(context).colorScheme;
    return PressScale(
      child: Material(
        color: scheme.surface,
        elevation: 3,
        borderRadius: BorderRadius.circular(16),
        child: IconButton(
          tooltip: tooltip,
          onPressed: onPressed,
          icon: icon,
          iconSize: 30,
          color: scheme.onSurface,
          padding: const EdgeInsets.all(14),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.centerRight,
      child: Padding(
        padding: const EdgeInsets.only(right: 12),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            _button(
              context,
              tooltip: tr('Моё местоположение'),
              icon: const Icon(Icons.near_me),
              onPressed: () => _goToMe(context),
            ),
            const SizedBox(height: 16),
            _button(
              context,
              tooltip: tr('Повернуть на север'),
              icon: StreamBuilder<MapEvent>(
                stream: controller.mapEventStream,
                builder: (context, snapshot) {
                  final rotation = snapshot.data?.camera.rotation ?? 0;
                  return Transform.rotate(angle: (rotation - 45) * math.pi / 180, child: const Icon(Icons.explore));
                },
              ),
              onPressed: () => _flight.to(rotation: 0, animate: !MediaQuery.disableAnimationsOf(context)),
            ),
          ],
        ),
      ),
    );
  }
}
