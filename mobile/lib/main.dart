import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'api.dart';
import 'screens/login_screen.dart';
import 'screens/map_screen.dart';
import 'widgets/emergency.dart';
import 'i18n.dart';

Future<void> main() async {
  final binding = WidgetsFlutterBinding.ensureInitialized();
  await loadLang(binding.platformDispatcher.locale.languageCode);
  final api = Api();
  await api.loadTokens();
  // Будим сервер сразу, пока человек смотрит на экран.
  unawaited(api.wake().catchError((_) {}));
  runApp(JardamApp(api: api));
}

class JardamApp extends StatefulWidget {
  const JardamApp({super.key, required this.api});

  final Api api;

  @override
  State<JardamApp> createState() => _JardamAppState();
}

class _JardamAppState extends State<JardamApp> {
  static ThemeData _theme(Brightness brightness) => ThemeData(
    colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFFC2255C), brightness: brightness),
    useMaterial3: true,
  );

  @override
  void initState() {
    super.initState();
    lang.addListener(_onLanguageChange);
  }

  @override
  void dispose() {
    lang.removeListener(_onLanguageChange);
    super.dispose();
  }

  /// Перерисовать всё, включая const-виджеты, не теряя состояние (карта, SOS, формы).
  void _onLanguageChange() {
    void rebuild(Element element) {
      element.markNeedsBuild();
      element.visitChildren(rebuild);
    }

    setState(() {});
    (context as Element).visitChildren(rebuild);
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      locale: Locale(lang.value),
      supportedLocales: [for (final code in languages.keys) Locale(code)],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      title: 'Jardam',
      debugShowCheckedModeBanner: false,
      theme: _theme(Brightness.light),
      darkTheme: _theme(Brightness.dark),
      home: AuthGate(api: widget.api),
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
            const Align(alignment: Alignment.centerRight, child: LanguageButton()),
            const SizedBox(height: 8),
            if (_checkError == null) ...[
              const Center(child: CircularProgressIndicator()),
              const SizedBox(height: 16),
              Text(tr('Проверяем вход…'), textAlign: TextAlign.center),
            ] else ...[
              Text(tr(_checkError!), textAlign: TextAlign.center),
              const SizedBox(height: 16),
              FilledButton(onPressed: _checkSession, child: Text(tr('Повторить'))),
              TextButton(onPressed: () => api.logout(), child: Text(tr('Выйти'))),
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
