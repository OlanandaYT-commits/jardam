import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:geolocator/geolocator.dart';

void main() => runApp(const MaterialApp(debugShowCheckedModeBanner: false, home: AuthScreen()));

const _pink = Color(0xFFF3B7C0);
const _wine = Color(0xFF3E1F25);
const _govNumbers = {'101', '102', '103'};

class Incident {
  final String id, category, description;
  final double lat, lng;
  final DateTime createdAt;
  final bool isRestricted;
  String status;

  Incident({
    required this.id,
    required this.category,
    required this.description,
    required this.lat,
    required this.lng,
    required this.createdAt,
    this.isRestricted = false,
    this.status = 'Новый вызов',
  });
}

String _formatTime(DateTime t) =>
    '${t.day.toString().padLeft(2, '0')}.${t.month.toString().padLeft(2, '0')} '
    '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';

class AuthScreen extends StatefulWidget {
  const AuthScreen({super.key});

  @override
  State<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends State<AuthScreen> {
  final _phoneCtrl = TextEditingController(text: '+996500072850');
  final _passCtrl = TextEditingController();
  bool _isRegister = false;
  String _errorText = '';

  static final Map<String, String> _users = {
    '+996500072850': '1234',
    '101': '1234',
    '102': '1234',
    '103': '1234',
  };

  @override
  void dispose() {
    _phoneCtrl.dispose();
    _passCtrl.dispose();
    super.dispose();
  }

  void _submit() {
    final phone = _phoneCtrl.text.trim();
    final pass = _passCtrl.text.trim();

    if (phone.isEmpty || pass.isEmpty) {
      setState(() => _errorText = 'Заполните телефон и пароль');
      return;
    }

    if (_isRegister) {
      if (_users.containsKey(phone)) {
        setState(() => _errorText = 'Этот номер уже зарегистрирован');
        return;
      }
      if (pass.length < 4) {
        setState(() => _errorText = 'Пароль — минимум 4 символа');
        return;
      }
      _users[phone] = pass;
      _openMap(phone);
    } else if (_users[phone] == pass) {
      _openMap(phone);
    } else {
      setState(() => _errorText = 'Неверный телефон или пароль');
    }
  }

  void _openMap(String phone) {
    Navigator.pushReplacement(
      context,
      MaterialPageRoute(
        builder: (_) => EmergencyMapScreen(
          userPhone: phone,
          isGovernment: _govNumbers.contains(phone),
        ),
      ),
    );
  }

  InputDecoration _decoration(String label) => InputDecoration(
        labelText: label,
        labelStyle: const TextStyle(color: Colors.white60),
        enabledBorder: const UnderlineInputBorder(borderSide: BorderSide(color: Colors.white38)),
        focusedBorder: const UnderlineInputBorder(borderSide: BorderSide(color: _pink)),
      );

  ButtonStyle get _buttonStyle => ElevatedButton.styleFrom(
        backgroundColor: _pink,
        foregroundColor: _wine,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(25)),
      );

  void _showResetPasswordSheet() {
    final resetPhoneCtrl = TextEditingController(text: _phoneCtrl.text);
    final codeCtrl = TextEditingController();
    final newPassCtrl = TextEditingController();
    bool codeSent = false;
    String sheetError = '';

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: const Color(0xFF1E1719),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) => StatefulBuilder(
        builder: (sheetContext, setModalState) => Padding(
          padding: EdgeInsets.only(
            bottom: MediaQuery.of(sheetContext).viewInsets.bottom + 20,
            left: 20,
            right: 20,
            top: 20,
          ),
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Восстановление пароля',
                    style: TextStyle(color: _pink, fontSize: 20, fontWeight: FontWeight.bold)),
                const SizedBox(height: 8),
                Text(
                  codeSent
                      ? 'Демо-режим: введите код 1234 и новый пароль'
                      : 'Введите номер телефона для получения кода сброса',
                  style: const TextStyle(color: Colors.white70, fontSize: 13),
                ),
                const SizedBox(height: 16),
                TextField(
                  controller: resetPhoneCtrl,
                  enabled: !codeSent,
                  keyboardType: TextInputType.phone,
                  style: const TextStyle(color: Colors.white),
                  decoration: _decoration('Телефон'),
                ),
                if (codeSent) ...[
                  const SizedBox(height: 12),
                  TextField(
                    controller: codeCtrl,
                    keyboardType: TextInputType.number,
                    style: const TextStyle(color: Colors.white),
                    decoration: _decoration('Код из SMS (1234)'),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: newPassCtrl,
                    obscureText: true,
                    style: const TextStyle(color: Colors.white),
                    decoration: _decoration('Новый пароль'),
                  ),
                ],
                if (sheetError.isNotEmpty) ...[
                  const SizedBox(height: 12),
                  Text(sheetError, style: const TextStyle(color: Colors.redAccent, fontSize: 13)),
                ],
                const SizedBox(height: 20),
                SizedBox(
                  width: double.infinity,
                  height: 48,
                  child: ElevatedButton(
                    style: _buttonStyle,
                    onPressed: () {
                      final ph = resetPhoneCtrl.text.trim();
                      if (!codeSent) {
                        if (_govNumbers.contains(ph)) {
                          setModalState(() => sheetError = 'Пароль госслужбы меняет администратор');
                        } else if (!_users.containsKey(ph)) {
                          setModalState(() => sheetError = 'Пользователь с таким номером не найден');
                        } else {
                          setModalState(() {
                            codeSent = true;
                            sheetError = '';
                          });
                        }
                        return;
                      }

                      final newPass = newPassCtrl.text.trim();
                      if (codeCtrl.text.trim() != '1234' || newPass.length < 4) {
                        setModalState(() => sheetError = 'Неверный код или пароль короче 4 символов');
                        return;
                      }
                      setState(() {
                        _users[ph] = newPass;
                        _phoneCtrl.text = ph;
                        _passCtrl.text = newPass;
                        _errorText = '';
                      });
                      Navigator.pop(ctx);
                      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
                        content: Text('Пароль обновлен! Нажмите «Войти»'),
                        backgroundColor: Colors.green,
                      ));
                    },
                    child: Text(
                      codeSent ? 'Сохранить новый пароль' : 'Получить код',
                      style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF171213),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Jardam',
                    style: TextStyle(color: _pink, fontSize: 36, fontWeight: FontWeight.bold)),
                const SizedBox(height: 6),
                const Text('Карта происшествий Бишкека и кнопка SOS',
                    style: TextStyle(color: Colors.white70, fontSize: 14)),
                const SizedBox(height: 36),
                TextField(
                  controller: _phoneCtrl,
                  keyboardType: TextInputType.phone,
                  style: const TextStyle(color: Colors.white),
                  decoration: _decoration('Телефон (102 — для госорганов)'),
                ),
                const SizedBox(height: 16),
                TextField(
                  controller: _passCtrl,
                  obscureText: true,
                  style: const TextStyle(color: Colors.white),
                  decoration: _decoration('Пароль'),
                ),
                const SizedBox(height: 12),
                if (_errorText.isNotEmpty)
                  Wrap(
                    crossAxisAlignment: WrapCrossAlignment.center,
                    spacing: 8,
                    children: [
                      Text(_errorText, style: const TextStyle(color: _pink, fontSize: 13)),
                      TextButton(
                        onPressed: _showResetPasswordSheet,
                        child: const Text('Восстановить пароль',
                            style: TextStyle(
                                color: Colors.white,
                                decoration: TextDecoration.underline,
                                fontSize: 13)),
                      ),
                    ],
                  ),
                const SizedBox(height: 20),
                SizedBox(
                  width: double.infinity,
                  height: 50,
                  child: ElevatedButton(
                    style: _buttonStyle,
                    onPressed: _submit,
                    child: Text(_isRegister ? 'Зарегистрироваться' : 'Войти',
                        style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                  ),
                ),
                const SizedBox(height: 12),
                Center(
                  child: TextButton(
                    onPressed: () => setState(() {
                      _isRegister = !_isRegister;
                      _errorText = '';
                    }),
                    child: Text(
                      _isRegister ? 'Уже есть аккаунт? Войти' : 'Первый раз? Регистрация',
                      style: const TextStyle(color: _pink),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class EmergencyMapScreen extends StatefulWidget {
  final String userPhone;
  final bool isGovernment;

  const EmergencyMapScreen({super.key, required this.userPhone, required this.isGovernment});

  @override
  State<EmergencyMapScreen> createState() => _EmergencyMapScreenState();
}

class _EmergencyMapScreenState extends State<EmergencyMapScreen> {
  final MapController _mapController = MapController();
  LatLng _center = const LatLng(42.8746, 74.5698);
  Position? _userPos;
  int _hoursFilter = 168;
  String _categoryFilter = 'all';

  static final List<Incident> _incidents = [
    Incident(
      id: '1',
      category: 'fire',
      description: 'Возгорание сухостоя возле парка',
      lat: 42.8746,
      lng: 74.5698,
      createdAt: DateTime.now().subtract(const Duration(hours: 2)),
    ),
    Incident(
      id: '2',
      category: 'disaster',
      description: 'Прорыв трубы, затоплена дорога',
      lat: 42.8650,
      lng: 74.5850,
      createdAt: DateTime.now().subtract(const Duration(days: 2)),
    ),
    Incident(
      id: '3',
      category: 'crime',
      description: 'Вооруженное нападение (Видно только милиции)',
      lat: 42.8790,
      lng: 74.5750,
      createdAt: DateTime.now().subtract(const Duration(minutes: 25)),
      isRestricted: true,
    ),
  ];

  @override
  void initState() {
    super.initState();
    _initLocation();
  }

  @override
  void dispose() {
    _mapController.dispose();
    super.dispose();
  }

  Future<void> _initLocation() async {
    try {
      var perm = await Geolocator.checkPermission();
      if (perm == LocationPermission.denied) {
        perm = await Geolocator.requestPermission();
      }
      if (perm != LocationPermission.whileInUse && perm != LocationPermission.always) return;

      final pos = await Geolocator.getCurrentPosition();
      if (!mounted) return;
      setState(() {
        _userPos = pos;
        _center = LatLng(pos.latitude, pos.longitude);
      });
      _mapController.move(_center, 14.0);
    } catch (e) {
      debugPrint('Ошибка геолокации: $e');
    }
  }

  List<Incident> get _visibleIncidents {
    final cutoff = DateTime.now().subtract(Duration(hours: _hoursFilter));
    return _incidents.where((i) {
      final accessOk = widget.isGovernment || !i.isRestricted;
      final timeOk = i.createdAt.isAfter(cutoff);
      final catOk = _categoryFilter == 'all' ||
          i.category == _categoryFilter ||
          (_categoryFilter == 'crime' && i.category == 'sos');
      return accessOk && timeOk && catOk;
    }).toList();
  }

  List<Incident> get _nearbyThreats {
    final pos = _userPos;
    if (pos == null) return [];
    final cutoff = DateTime.now().subtract(const Duration(hours: 24));
    return _incidents
        .where((i) =>
            !i.isRestricted &&
            i.createdAt.isAfter(cutoff) &&
            Geolocator.distanceBetween(pos.latitude, pos.longitude, i.lat, i.lng) <= 2000)
        .toList();
  }

  void _showMessage(String text, {Color? color}) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(text),
      backgroundColor: color,
      duration: const Duration(seconds: 4),
    ));
  }

  void _sendSOS() {
    final lat = _userPos?.latitude ?? _center.latitude;
    final lng = _userPos?.longitude ?? _center.longitude;
    setState(() {
      _incidents.add(Incident(
        id: DateTime.now().millisecondsSinceEpoch.toString(),
        category: 'sos',
        description: _userPos != null
            ? 'SOS! Человек не может указать адрес.'
            : 'SOS! GPS недоступен, указана точка прицела на карте.',
        lat: lat,
        lng: lng,
        createdAt: DateTime.now(),
        isRestricted: true,
      ));
    });
    _showMessage('SOS сохранён только в приложении (демо). Для помощи звоните 112!',
        color: Colors.red);
  }

  void _openReport() {
    String cat = 'fire';
    final ctrl = TextEditingController();

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (sheetContext, setModalState) => Padding(
          padding: EdgeInsets.only(
            bottom: MediaQuery.of(sheetContext).viewInsets.bottom + 16,
            left: 16,
            right: 16,
            top: 16,
          ),
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  'Координаты: ${_center.latitude.toStringAsFixed(4)}, ${_center.longitude.toStringAsFixed(4)}',
                  style: const TextStyle(fontWeight: FontWeight.bold),
                ),
                const Text('Если не знаете адрес — наведите прицел карты на место',
                    style: TextStyle(fontSize: 12, color: Colors.grey)),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: cat,
                  isExpanded: true,
                  items: const [
                    DropdownMenuItem(value: 'fire', child: Text('Пожар / Дым')),
                    DropdownMenuItem(value: 'disaster', child: Text('Природное ЧС / Авария')),
                    DropdownMenuItem(value: 'medical', child: Text('Нужна скорая помощь')),
                    DropdownMenuItem(
                        value: 'crime', child: Text('Нападение / Убийство (Скрыто от граждан)')),
                  ],
                  onChanged: (v) => setModalState(() => cat = v!),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: ctrl,
                  decoration: const InputDecoration(
                    labelText: 'Описание ситуации',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 16),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    style: ElevatedButton.styleFrom(
                        backgroundColor: Colors.blue.shade800, foregroundColor: Colors.white),
                    onPressed: () {
                      final text = ctrl.text.trim();
                      final lower = text.toLowerCase();
                      bool has(List<String> words) => words.any(lower.contains);

                      String finalCat = cat;
                      if (cat == 'crime' || has(['убили', 'нож', 'напали', 'стреляют'])) {
                        finalCat = 'crime';
                      } else if (has(['пожар', 'огонь', 'горит', 'дым'])) {
                        finalCat = 'fire';
                      }
                      final isHidden = finalCat == 'crime';

                      setState(() {
                        _incidents.add(Incident(
                          id: DateTime.now().millisecondsSinceEpoch.toString(),
                          category: finalCat,
                          description: text.isEmpty ? 'Без описания' : text,
                          lat: _center.latitude,
                          lng: _center.longitude,
                          createdAt: DateTime.now(),
                          isRestricted: isHidden,
                        ));
                      });
                      Navigator.pop(ctx);
                      _showMessage(
                        isHidden
                            ? 'Сигнал скрыт от граждан (демо). Для помощи звоните 112!'
                            : 'Событие добавлено на карту (демо). Для помощи звоните 112!',
                        color: isHidden ? Colors.deepPurple : Colors.green,
                      );
                    },
                    child: const Text('Отправить сигнал'),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  void _openGovDispatchPanel() {
    final activeAlerts = _incidents.reversed.toList();

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => StatefulBuilder(
        builder: (sheetContext, setModalState) => Container(
          height: MediaQuery.of(sheetContext).size.height * 0.7,
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Панель Госорганов (Милиция / МЧС / 103)',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.red)),
              const SizedBox(height: 8),
              Expanded(
                child: ListView.builder(
                  itemCount: activeAlerts.length,
                  itemBuilder: (_, idx) {
                    final item = activeAlerts[idx];
                    final dispatched = item.status == 'Экипаж выехал';
                    return Card(
                      color: item.isRestricted ? Colors.red.shade50 : Colors.white,
                      child: ListTile(
                        leading: Icon(
                          item.isRestricted
                              ? Icons.warning_amber_rounded
                              : Icons.local_fire_department,
                          color: item.isRestricted ? Colors.red : Colors.orange,
                        ),
                        title: Text('${item.category.toUpperCase()} — ${item.description}',
                            style: const TextStyle(fontWeight: FontWeight.bold)),
                        subtitle: Text(
                            'Время: ${_formatTime(item.createdAt)} | Статус: ${item.status}'),
                        trailing: ElevatedButton(
                          onPressed: dispatched
                              ? null
                              : () {
                                  setState(() => item.status = 'Экипаж выехал');
                                  setModalState(() {});
                                },
                          child: const Text('Выехать'),
                        ),
                      ),
                    );
                  },
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final threats = _nearbyThreats;
    final markers = _visibleIncidents
        .map((inc) => Marker(
              point: LatLng(inc.lat, inc.lng),
              width: 40,
              height: 40,
              child: GestureDetector(
                onTap: () => _showMessage(
                    '${inc.category.toUpperCase()} (${_formatTime(inc.createdAt)}): ${inc.description}'),
                child: Icon(
                  inc.isRestricted ? Icons.gpp_bad : Icons.location_on,
                  color: inc.isRestricted
                      ? Colors.purple
                      : (inc.category == 'fire' ? Colors.red : Colors.orange),
                  size: 40,
                ),
              ),
            ))
        .toList();

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.isGovernment ? 'Jardam [ГОСОРГАНЫ]' : 'Jardam — Карта ЧС',
            style: const TextStyle(fontSize: 16)),
        backgroundColor: widget.isGovernment ? Colors.red.shade900 : null,
        foregroundColor: widget.isGovernment ? Colors.white : null,
        actions: [
          DropdownButton<int>(
            value: _hoursFilter,
            dropdownColor: widget.isGovernment ? Colors.red.shade900 : Colors.white,
            style: TextStyle(color: widget.isGovernment ? Colors.white : Colors.black),
            underline: const SizedBox(),
            items: const [
              DropdownMenuItem(value: 3, child: Text('За 3 часа')),
              DropdownMenuItem(value: 24, child: Text('За 24 часа')),
              DropdownMenuItem(value: 72, child: Text('За 3 дня')),
              DropdownMenuItem(value: 168, child: Text('За неделю')),
            ],
            onChanged: (val) => setState(() => _hoursFilter = val!),
          ),
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () => Navigator.pushReplacement(
              context,
              MaterialPageRoute(builder: (_) => const AuthScreen()),
            ),
          ),
        ],
      ),
      body: Stack(
        children: [
          FlutterMap(
            mapController: _mapController,
            options: MapOptions(
              initialCenter: _center,
              initialZoom: 14.0,
              onPositionChanged: (camera, _) => _center = camera.center,
            ),
            children: [
              TileLayer(
                urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                userAgentPackageName: 'com.jardam.app',
              ),
              MarkerLayer(markers: markers),
              const SimpleAttributionWidget(source: Text('OpenStreetMap contributors')),
            ],
          ),
          const IgnorePointer(
            child: Center(child: Icon(Icons.my_location, color: Colors.black54, size: 30)),
          ),
          Positioned(
            top: 10,
            left: 12,
            right: 12,
            child: SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: [
                  _filterChip('Все', 'all'),
                  _filterChip('Пожары', 'fire'),
                  _filterChip('ЧС / Аварии', 'disaster'),
                  _filterChip('Скорая', 'medical'),
                  if (widget.isGovernment) _filterChip('Криминал / SOS', 'crime'),
                ],
              ),
            ),
          ),
          if (threats.isNotEmpty && !widget.isGovernment)
            Positioned(
              top: 60,
              left: 16,
              right: 16,
              child: Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                    color: Colors.red.shade800, borderRadius: BorderRadius.circular(8)),
                child: Text(
                  'ПРЕДУПРЕЖДЕНИЕ! Рядом с вами ЧС: ${threats.last.description}',
                  style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
                ),
              ),
            ),
        ],
      ),
      floatingActionButtonLocation: FloatingActionButtonLocation.centerFloat,
      floatingActionButton: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16),
        child: widget.isGovernment
            ? SizedBox(
                width: double.infinity,
                child: FloatingActionButton.extended(
                  backgroundColor: Colors.red.shade900,
                  foregroundColor: Colors.white,
                  onPressed: _openGovDispatchPanel,
                  icon: const Icon(Icons.notifications_active),
                  label: Text('Вызовы Госорганов (${_incidents.length})'),
                ),
              )
            : Row(
                children: [
                  Expanded(
                    flex: 2,
                    child: FloatingActionButton.extended(
                      heroTag: 'rep',
                      backgroundColor: Colors.blue.shade800,
                      foregroundColor: Colors.white,
                      onPressed: _openReport,
                      icon: const Icon(Icons.add_alert),
                      label: const Text('Сообщить о ЧС'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(flex: 1, child: _sosButton()),
                ],
              ),
      ),
    );
  }

  Widget _sosButton() {
    return RawGestureDetector(
      gestures: {
        LongPressGestureRecognizer: GestureRecognizerFactoryWithHandlers<LongPressGestureRecognizer>(
          () => LongPressGestureRecognizer(duration: const Duration(seconds: 2)),
          (recognizer) => recognizer.onLongPress = _sendSOS,
        ),
      },
      child: FloatingActionButton.extended(
        heroTag: 'sos',
        backgroundColor: Colors.red,
        foregroundColor: Colors.white,
        onPressed: () => _showMessage('Удерживайте SOS 2 секунды!'),
        label: const Text('SOS', style: TextStyle(fontWeight: FontWeight.bold)),
      ),
    );
  }

  Widget _filterChip(String label, String value) {
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: ChoiceChip(
        label: Text(label),
        selected: _categoryFilter == value,
        onSelected: (_) => setState(() => _categoryFilter = value),
      ),
    );
  }
}