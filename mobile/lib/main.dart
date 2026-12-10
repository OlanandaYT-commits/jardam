import 'package:flutter/material.dart';

import 'api.dart';
import 'screens/login_screen.dart';
import 'screens/map_screen.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Api.instance.loadTokens();
  runApp(const JardamApp());
}

class JardamApp extends StatelessWidget {
  const JardamApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Jardam',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFFC2255C)), useMaterial3: true),
      home: const AuthGate(),
    );
  }
}

/// Есть сохранённый токен — сразу карта, иначе экран входа.
class AuthGate extends StatefulWidget {
  const AuthGate({super.key});

  @override
  State<AuthGate> createState() => _AuthGateState();
}

class _AuthGateState extends State<AuthGate> {
  late bool _loggedIn = Api.instance.isLoggedIn;

  @override
  void initState() {
    super.initState();
    if (_loggedIn) _checkSession();
  }

  /// Токен мог протухнуть насовсем. Без сети не разлогиниваем.
  Future<void> _checkSession() async {
    try {
      await Api.instance.me();
    } on ApiException catch (e) {
      if (e.status == 401) {
        await Api.instance.logout();
        if (mounted) setState(() => _loggedIn = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loggedIn) {
      return MapScreen(
        onLogout: () async {
          await Api.instance.logout();
          setState(() => _loggedIn = false);
        },
      );
    }
    return LoginScreen(onLoggedIn: () => setState(() => _loggedIn = true));
  }
}
