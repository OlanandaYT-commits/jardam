import 'package:flutter/material.dart';

import '../api.dart';
import '../widgets/emergency.dart';
import '../i18n.dart';
import '../phone.dart';
import '../theme.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.api});

  final Api api;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _phone = TextEditingController();
  final _code = TextEditingController();
  bool _codeSent = false;
  bool _busy = false;
  late String? _error = widget.api.notice;

  void _next() {
    if (!isPhone(_phone.text)) {
      setState(() => _error = 'Введите номер телефона, например +996 700 123 456');
      return;
    }
    setState(() {
      _codeSent = true;
      _error = null;
    });
  }

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await widget.api.loginBySms(_phone.text, _code.text);
      // Дальше экран сменит AuthGate.
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  void dispose() {
    _phone.dispose();
    _code.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            const Row(mainAxisAlignment: MainAxisAlignment.end, children: [ThemeButton(), LanguageButton()]),
            Row(
              children: [
                Container(
                  width: 48,
                  height: 48,
                  padding: const EdgeInsets.all(3),
                  decoration: const BoxDecoration(
                    shape: BoxShape.circle,
                    color: Color(0xFFD62839),
                    boxShadow: [
                      BoxShadow(
                        color: Color(0x1F0F223D),
                        blurRadius: 8,
                        offset: Offset(0, 2),
                      ),
                    ],
                  ),
                  child: ClipOval(
                    child: Image.asset('assets/icon.png', fit: BoxFit.cover),
                  ),
                ),
                const SizedBox(width: 12),
                Text('Jardam', style: theme.textTheme.displaySmall?.copyWith(color: theme.colorScheme.primary)),
              ],
            ),
            Text(tr('Карта происшествий Бишкека и кнопка SOS')),
            const SizedBox(height: 32),
            TextField(
              controller: _phone,
              enabled: !_codeSent,
              keyboardType: TextInputType.phone,
              autofillHints: const [AutofillHints.telephoneNumber],
              onSubmitted: (_) => _codeSent ? null : _next(),
              decoration: InputDecoration(labelText: tr('Телефон'), hintText: '+996 700 123 456'),
            ),
            if (_codeSent) ...[
              const SizedBox(height: 12),
              TextField(
                controller: _code,
                autofocus: true,
                keyboardType: TextInputType.number,
                onSubmitted: (_) => _busy ? null : _submit(),
                decoration: InputDecoration(labelText: tr('Код из СМС'), helperText: tr('Демо: подойдёт код 0000')),
              ),
            ],
            if (_error != null) ...[
              const SizedBox(height: 12),
              Text(tr(_error!), style: TextStyle(color: theme.colorScheme.error)),
            ],
            const SizedBox(height: 12),
            WakingNotice(waking: widget.api.waking),
            const SizedBox(height: 12),
            FilledButton(
              onPressed: _busy ? null : (_codeSent ? _submit : _next),
              child: _busy
                  ? const SizedBox.square(dimension: 18, child: CircularProgressIndicator(strokeWidth: 2))
                  : Text(_codeSent ? tr('Войти') : tr('Получить код')),
            ),
            if (_codeSent)
              TextButton(
                onPressed: _busy
                    ? null
                    : () => setState(() {
                        _codeSent = false;
                        _code.clear();
                        _error = null;
                      }),
                child: Text(tr('Другой номер')),
              ),
            const SizedBox(height: 32),
            Text(tr('Экстренные телефоны'), style: theme.textTheme.titleSmall),
            const SizedBox(height: 8),
            const EmergencyNumbers(),
          ],
        ),
      ),
    );
  }
}
