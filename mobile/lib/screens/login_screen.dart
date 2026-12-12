import 'package:flutter/material.dart';

import '../api.dart';
import '../widgets/emergency.dart';
import '../i18n.dart';
import '../theme.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.api});

  final Api api;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _phone = TextEditingController();
  final _password = TextEditingController();
  final _name = TextEditingController();
  bool _register = false;
  bool _busy = false;
  late String? _error = widget.api.notice;

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      if (_register) {
        await widget.api.register(_phone.text, _password.text, _name.text.trim());
      } else {
        await widget.api.login(_phone.text, _password.text);
      }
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
    _password.dispose();
    _name.dispose();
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
              keyboardType: TextInputType.phone,
              autofillHints: const [AutofillHints.telephoneNumber],
              decoration: InputDecoration(labelText: tr('Телефон'), hintText: '+996 700 123 456'),
            ),
            const SizedBox(height: 12),
            if (_register) ...[
              TextField(
                controller: _name,
                decoration: InputDecoration(labelText: tr('Имя (необязательно)')),
              ),
              const SizedBox(height: 12),
            ],
            TextField(
              controller: _password,
              obscureText: true,
              onSubmitted: (_) => _busy ? null : _submit(),
              decoration: InputDecoration(
                labelText: tr('Пароль'),
                helperText: _register ? tr('Не короче 8 символов и не только цифры') : null,
              ),
            ),
            if (_error != null) ...[
              const SizedBox(height: 12),
              Text(tr(_error!), style: TextStyle(color: theme.colorScheme.error)),
            ],
            const SizedBox(height: 12),
            WakingNotice(waking: widget.api.waking),
            const SizedBox(height: 12),
            FilledButton(
              onPressed: _busy ? null : _submit,
              child: _busy
                  ? const SizedBox.square(dimension: 18, child: CircularProgressIndicator(strokeWidth: 2))
                  : Text(_register ? tr('Зарегистрироваться') : tr('Войти')),
            ),
            TextButton(
              onPressed: _busy ? null : () => setState(() => _register = !_register),
              child: Text(_register ? tr('У меня уже есть аккаунт') : tr('Первый раз? Регистрация')),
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
