#!/usr/bin/env bash
# Дописывает настройки платформ после flutter create: разрешения, имя приложения,
# http без шифрования (только отладка Android и локальная сеть iOS).
# android/ уже лежит в репозитории, ios/ создаётся здесь. Запускать можно повторно.
# Код в lib/ и test/ flutter create не трогает.
set -euo pipefail
cd "$(dirname "$0")"

flutter create . --platforms=android,ios --project-name jardam_mobile --org kg.jardam

python3 - <<'PY'
import pathlib, re

manifest = pathlib.Path("android/app/src/main/AndroidManifest.xml")
if manifest.exists():
    s = manifest.read_text()
    perms = [
        "android.permission.INTERNET",
        "android.permission.ACCESS_FINE_LOCATION",
        "android.permission.ACCESS_COARSE_LOCATION",
    ]
    add = "".join(f'    <uses-permission android:name="{p}"/>\n' for p in perms if p not in s)
    s = s.replace("    <application", add + "    <application", 1)
    # В релизе http без шифрования запрещён.
    s = re.sub(r'\s*android:usesCleartextTraffic="[^"]*"', "", s)
    s = re.sub(r'android:label="[^"]*"', 'android:label="Jardam"', s, count=1)
    # Токены не должны уезжать в облачную копию: на другом телефоне их не расшифровать.
    if "android:allowBackup" not in s:
        s = s.replace("<application", '<application\n        android:allowBackup="false"', 1)
    manifest.write_text(s)
    print("AndroidManifest.xml: разрешения и имя приложения прописаны")

debug = pathlib.Path("android/app/src/debug/AndroidManifest.xml")
if debug.exists():
    s = debug.read_text()
    if "usesCleartextTraffic" not in s:
        s = s.replace("</manifest>", '    <application android:usesCleartextTraffic="true"/>\n</manifest>')
        debug.write_text(s)
    print("debug/AndroidManifest.xml: http разрешён только в отладке")

plist = pathlib.Path("ios/Runner/Info.plist")
if plist.exists():
    s = plist.read_text()
    # Старые версии скрипта разрешали любой http: сужаем до локальной сети.
    s = s.replace("<key>NSAllowsArbitraryLoads</key>", "<key>NSAllowsLocalNetworking</key>")
    extra = ""
    if "NSLocationWhenInUseUsageDescription" not in s:
        extra += (
            "\t<key>NSLocationWhenInUseUsageDescription</key>\n"
            "\t<string>Чтобы показать происшествия рядом и отправить SOS с вашими координатами</string>\n"
        )
    if "NSAppTransportSecurity" not in s:
        extra += (
            "\t<key>NSAppTransportSecurity</key>\n"
            "\t<dict>\n\t\t<key>NSAllowsLocalNetworking</key>\n\t\t<true/>\n\t</dict>\n"
        )
    idx = s.rfind("</dict>")
    plist.write_text(s[:idx] + extra + s[idx:])
    print("Info.plist: геопозиция и локальная сеть разрешены")
PY

flutter pub get
echo "Готово. Запуск: flutter run"
