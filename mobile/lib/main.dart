import 'dart:async';

import 'package:flutter/material.dart';

import 'api.dart';
import 'screens/login_screen.dart';
import 'screens/map_screen.dart';
import 'widgets/emergency.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final api = Api();
  await api.loadTokens();
  // Будим сервер сразу, пока человек смотрит на экран.
  unawaited(api.wake().catchError((_) {}));
  runApp(JardamApp(api: api));
}

class JardamApp extends StatelessWidget {
  const JardamApp({super.key, required this.api});

  final Api api;

  static ThemeData _theme(Brightness brightness) => ThemeData(
    colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFFC2255C), brightness: brightness),
    useMaterial3: true,
  );

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Jardam',
      debugShowCheckedModeBanner: false,
      theme: _theme(Brightness.light),
      darkTheme: _theme(Brightness.dark),
      home: AuthGate(api: api),
    );
  }
}

/// Житель с токеном — карта, иначе вход. Сессия кончилась — обратно на вход.
class AuthGate extends StatefulWidget {
  const AuthGate({super.key, required this.api});

  final Api api;

  @override
  State<AuthGate> createState() => _AuthGateState();
}

class _AuthGateState extends State<AuthGate> {
  String? _checkError;

  @override
  void initState() {
    super.initState();
    widget.api.loggedIn.addListener(_onSessionChange);
    if (widget.api.loggedIn.value) _checkSession();
  }

  @override
  void dispose() {
    widget.api.loggedIn.removeListener(_onSessionChange);
    super.dispose();
  }

  void _onSessionChange() {
    if (!mounted) return;
    // Закрыть открытые поверх карты листы и диалоги.
    if (!widget.api.loggedIn.value) Navigator.of(context).popUntil((route) => route.isFirst);
    setState(() => _checkError = null);
  }

  /// Токен мог протухнуть или принадлежать службе. Без сети не разлогиниваем.
  Future<void> _checkSession() async {
    if (_checkError != null) setState(() => _checkError = null);
    try {
      await widget.api.me();
      if (mounted) setState(() {});
    } on ApiException catch (e) {
      if (mounted) setState(() => _checkError = e.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    final api = widget.api;
    if (!api.loggedIn.value) return LoginScreen(api: api);
    if (api.roleConfirmed) return MapScreen(api: api);
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            const SizedBox(height: 48),
            if (_checkError == null) ...[
              const Center(child: CircularProgressIndicator()),
              const SizedBox(height: 16),
              const Text('Проверяем вход…', textAlign: TextAlign.center),
            ] else ...[
              Text(_checkError!, textAlign: TextAlign.center),
              const SizedBox(height: 16),
              FilledButton(onPressed: _checkSession, child: const Text('Повторить')),
              TextButton(onPressed: () => api.logout(), child: const Text('Выйти')),
            ],
            const SizedBox(height: 16),
            WakingNotice(waking: api.waking),
            const SizedBox(height: 32),
            const EmergencyNumbers(),
          ],
        ),
      ),
    );
  }
}
