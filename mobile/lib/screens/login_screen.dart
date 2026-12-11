import 'package:flutter/material.dart';

import '../api.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, required this.onLoggedIn});

  final VoidCallback onLoggedIn;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _phone = TextEditingController();
  final _code = TextEditingController();
  final _name = TextEditingController();
  bool _register = false;
  bool _busy = false;
  String? _error;

  Future<void> _submit() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      if (_register) {
        await Api.instance.register(_phone.text.trim(), _code.text, _name.text.trim());
      } else {
        await Api.instance.login(_phone.text.trim(), _code.text);
      }
      widget.onLoggedIn();
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            const SizedBox(height: 48),
            Text('Jardam', style: theme.textTheme.displaySmall?.copyWith(color: theme.colorScheme.primary)),
            const Text('Карта происшествий Бишкека и кнопка SOS'),
            const SizedBox(height: 32),
            TextField(
              controller: _phone,
              keyboardType: TextInputType.phone,
              decoration: const InputDecoration(labelText: 'Телефон', hintText: '+996 700 123 456'),
            ),
            const SizedBox(height: 12),
            if (_register) ...[
              TextField(
                controller: _name,
                decoration: const InputDecoration(labelText: 'Имя (необязательно)'),
              ),
              const SizedBox(height: 12),
            ],
            TextField(
              controller: _code,
              obscureText: true,
              decoration: InputDecoration(
                labelText: 'Пароль',
                helperText: _register ? 'Не короче 8 символов и не только цифры' : null,
              ),
            ),
            if (_error != null) ...[
              const SizedBox(height: 12),
              Text(_error!, style: TextStyle(color: theme.colorScheme.error)),
            ],
            const SizedBox(height: 24),
            FilledButton(onPressed: _busy ? null : _submit, child: Text(_register ? 'Зарегистрироваться' : 'Войти')),
            TextButton(
              onPressed: _busy ? null : () => setState(() => _register = !_register),
              child: Text(_register ? 'У меня уже есть аккаунт' : 'Первый раз? Регистрация'),
            ),
            const SizedBox(height: 24),
            Text('Локальное демо: citizen, пароль 0000', style: theme.textTheme.bodySmall),
          ],
        ),
      ),
    );
  }
}
