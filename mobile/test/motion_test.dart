import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jardam_mobile/widgets/motion.dart';
import 'package:latlong2/latlong.dart';

Widget screen(Widget child, {bool disableAnimations = false}) => MaterialApp(
  home: MediaQuery(
    data: MediaQueryData(disableAnimations: disableAnimations),
    child: Scaffold(body: Center(child: child)),
  ),
);

double scaleOf(WidgetTester tester) => tester.widget<AnimatedScale>(find.byType(AnimatedScale)).scale;

void main() {
  testWidgets('Нажатие вдавливает кнопку и не мешает самому нажатию', (tester) async {
    var taps = 0;
    await tester.pumpWidget(
      screen(
        PressScale(
          child: FilledButton(onPressed: () => taps++, child: const Text('ок')),
        ),
      ),
    );

    final finger = await tester.startGesture(tester.getCenter(find.text('ок')));
    await tester.pump();
    expect(scaleOf(tester), lessThan(1));
    await finger.up();
    await tester.pumpAndSettle();
    expect(scaleOf(tester), 1);
    expect(taps, 1);
  });

  testWidgets('«Убрать анимации»: кнопка не двигается, новое появляется сразу', (tester) async {
    await tester.pumpWidget(screen(const AppearIn(child: PressScale(child: Text('ок'))), disableAnimations: true));
    await tester.pump();
    expect(tester.widget<Opacity>(find.byType(Opacity)).opacity, 1);

    final finger = await tester.startGesture(tester.getCenter(find.text('ок')));
    await tester.pump();
    expect(scaleOf(tester), 1);
    await finger.up();
  });

  testWidgets('Карта летит к точке плавно и приходит точно в неё', (tester) async {
    final map = MapController();
    addTearDown(map.dispose);
    final flight = MapFlight(map, const TestVSync());
    addTearDown(flight.dispose);
    await tester.pumpWidget(
      MaterialApp(
        home: FlutterMap(
          mapController: map,
          options: const MapOptions(initialCenter: LatLng(42.87, 74.61), initialZoom: 13, initialRotation: 350),
          children: const [],
        ),
      ),
    );

    flight.to(center: const LatLng(42.90, 74.65), zoom: 15, rotation: 0);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 350));
    expect(map.camera.center.latitude, inExclusiveRange(42.87, 42.90));
    // С 350° к северу — коротким путём, а не через весь круг.
    expect(map.camera.rotation, greaterThan(350));

    await tester.pumpAndSettle();
    expect(map.camera.center.latitude, closeTo(42.90, 1e-6));
    expect(map.camera.zoom, 15);
    expect(map.camera.rotation, 0);
  });
}
