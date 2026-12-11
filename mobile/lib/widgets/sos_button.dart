import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../i18n.dart';
import 'motion.dart';

const sosHoldDuration = Duration(seconds: 2);

/// Срабатывает только после удержания 2 секунды, чтобы не отправить сигнал случайно.
class SosButton extends StatefulWidget {
  const SosButton({super.key, required this.onFire});

  final VoidCallback onFire;

  @override
  State<SosButton> createState() => _SosButtonState();
}

class _SosButtonState extends State<SosButton> with SingleTickerProviderStateMixin {
  static const _size = 92.0;

  // preserve: настройка «убрать анимации» не должна сокращать удержание.
  late final AnimationController _hold = AnimationController(
    vsync: this,
    duration: sosHoldDuration,
    animationBehavior: AnimationBehavior.preserve,
  )..addStatusListener(_onStatus);

  int? _pointer;

  void _onStatus(AnimationStatus status) {
    if (status != AnimationStatus.completed || _pointer == null) return;
    _pointer = null;
    _hold.reset();
    HapticFeedback.vibrate();
    widget.onFire();
  }

  void _press(PointerDownEvent event) {
    if (_pointer != null || event.buttons != kPrimaryButton) return;
    _pointer = event.pointer;
    HapticFeedback.mediumImpact();
    _hold.forward(from: 0);
  }

  void _release(int pointer, {bool hint = false}) {
    if (pointer != _pointer) return;
    _pointer = null;
    _hold.reset();
    if (hint) {
      ScaffoldMessenger.of(context)
        ..hideCurrentSnackBar()
        ..showSnackBar(SnackBar(content: Text(tr('Удерживайте кнопку SOS 2 секунды'))));
    }
  }

  void _move(PointerMoveEvent event) {
    // Палец уехал с кнопки: отменяем.
    final fromCenter = event.localPosition - const Offset(_size / 2, _size / 2);
    if (fromCenter.distance > _size * 0.75) _release(event.pointer);
  }

  @override
  void dispose() {
    _hold.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: tr('SOS: удерживайте две секунды, чтобы отправить сигнал службам'),
      onLongPress: widget.onFire,
      excludeSemantics: true,
      child: Listener(
        behavior: HitTestBehavior.opaque,
        onPointerDown: _press,
        onPointerMove: _move,
        onPointerUp: (e) => _release(e.pointer, hint: true),
        onPointerCancel: (e) => _release(e.pointer),
        child: SizedBox.square(
          dimension: _size,
          child: AnimatedBuilder(
            animation: _hold,
            builder: (context, _) => AnimatedScale(
              // Пока держат, кнопка чуть растёт.
              scale: _hold.value > 0 && !MediaQuery.disableAnimationsOf(context) ? 1.08 : 1,
              duration: tapDuration,
              child: Stack(
                alignment: Alignment.center,
                children: [
                  SizedBox.square(
                    dimension: _size - 6,
                    child: CircularProgressIndicator(
                      value: _hold.value,
                      strokeWidth: 6,
                      color: Theme.of(context).colorScheme.onSurface,
                    ),
                  ),
                  Container(
                    width: _size - 16,
                    height: _size - 16,
                    decoration: const BoxDecoration(
                      color: Color(0xFFD6122A),
                      shape: BoxShape.circle,
                      boxShadow: [BoxShadow(blurRadius: 8, color: Colors.black26)],
                    ),
                    alignment: Alignment.center,
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Text(
                          'SOS',
                          textScaler: TextScaler.noScaling,
                          style: TextStyle(color: Colors.white, fontSize: 22, fontWeight: FontWeight.bold),
                        ),
                        Text(
                          _hold.value > 0 ? tr('держите') : tr('держать 2 с'),
                          textScaler: TextScaler.noScaling,
                          style: const TextStyle(color: Colors.white, fontSize: 10),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
