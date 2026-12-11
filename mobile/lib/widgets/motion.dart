/// Простые плавные движения: нажатие, появление и перелёт карты.
/// Настройку телефона «убрать анимации» все они соблюдают.
library;

import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

const tapDuration = Duration(milliseconds: 180);
const appearDuration = Duration(milliseconds: 320);

/// Листы снизу выезжают чуть медленнее обычного.
const sheetMotion = AnimationStyle(duration: Duration(milliseconds: 380), reverseDuration: Duration(milliseconds: 280));

/// Чуть вдавливает то, что нажали. Само нажатие не перехватывает.
class PressScale extends StatefulWidget {
  const PressScale({super.key, required this.child});

  final Widget child;

  @override
  State<PressScale> createState() => _PressScaleState();
}

class _PressScaleState extends State<PressScale> {
  bool _down = false;

  void _set(bool down) {
    if (mounted && down != _down) setState(() => _down = down);
  }

  @override
  Widget build(BuildContext context) {
    final still = MediaQuery.disableAnimationsOf(context);
    return Listener(
      onPointerDown: (_) => _set(true),
      onPointerUp: (_) => _set(false),
      onPointerCancel: (_) => _set(false),
      child: AnimatedScale(
        scale: _down && !still ? 0.92 : 1,
        duration: tapDuration,
        curve: Curves.easeOut,
        child: widget.child,
      ),
    );
  }
}

/// Новое мягко проявляется и чуть поднимается.
class AppearIn extends StatelessWidget {
  const AppearIn({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => TweenAnimationBuilder<double>(
    tween: Tween(begin: 0, end: 1),
    duration: MediaQuery.disableAnimationsOf(context) ? Duration.zero : appearDuration,
    curve: Curves.easeOutCubic,
    builder: (context, t, child) => Opacity(
      opacity: t,
      child: Transform.translate(offset: Offset(0, 16 * (1 - t)), child: child),
    ),
    child: child,
  );
}

/// Точка на карте вырастает при появлении.
class PopIn extends StatelessWidget {
  const PopIn({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => TweenAnimationBuilder<double>(
    tween: Tween(begin: 0.4, end: 1),
    duration: MediaQuery.disableAnimationsOf(context) ? Duration.zero : appearDuration,
    curve: Curves.easeOutBack,
    builder: (context, scale, child) => Transform.scale(scale: scale, child: child),
    child: child,
  );
}

/// Плавный перелёт карты вместо прыжка.
class MapFlight {
  MapFlight(this.map, TickerProvider vsync)
    : _anim = AnimationController(vsync: vsync, duration: const Duration(milliseconds: 700));

  final MapController map;
  final AnimationController _anim;
  VoidCallback? _step;

  void to({LatLng? center, double? zoom, double? rotation, bool animate = true}) {
    final camera = map.camera;
    final from = camera.center;
    final fromZoom = camera.zoom;
    final fromRotation = camera.rotation;
    final end = center ?? from;
    final endZoom = zoom ?? fromZoom;
    final endRotation = rotation ?? fromRotation;
    // Поворот коротким путём: с 350° к 0° это 10°, а не весь круг.
    final turn = (endRotation - fromRotation + 180) % 360 - 180;

    _anim.stop();
    if (_step != null) _anim.removeListener(_step!);
    if (!animate) {
      map.moveAndRotate(end, endZoom, endRotation);
      return;
    }
    _step = () {
      final t = Curves.easeInOutCubic.transform(_anim.value);
      final done = t >= 1;
      map.moveAndRotate(
        done
            ? end
            : LatLng(
                from.latitude + (end.latitude - from.latitude) * t,
                from.longitude + (end.longitude - from.longitude) * t,
              ),
        done ? endZoom : fromZoom + (endZoom - fromZoom) * t,
        done ? endRotation : fromRotation + turn * t,
      );
    };
    _anim.addListener(_step!);
    _anim.forward(from: 0);
  }

  void dispose() => _anim.dispose();
}
