# mobile

Мобильное приложение гражданина: карта, сообщить о событии, SOS.

Стек ещё не выбран. Первый коммит сюда делается в ветке `mobile/init`.

- API: `http://<ip-машины>:8001/api/v1/`. С эмулятора Android: `http://10.0.2.2:8001/api/v1/`.
- Контракт: `../docs/openapi.json`. Клиент генерируется из него, запросы руками не пишем.
- CI (`.github/workflows/mobile.yml`) запускается только при изменениях в `mobile/`.
  Он сам определяет Flutter (`pubspec.yaml`) или React Native / Expo (`package.json`).
