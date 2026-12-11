#!/usr/bin/env bash
# Один раз после клонирования: создаёт папки android/ и ios/ и прописывает
# разрешения (интернет, геопозиция, http к локальному бэкенду).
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
    if "usesCleartextTraffic" not in s:
        s = s.replace("<application", '<application\n        android:usesCleartextTraffic="true"', 1)
    manifest.write_text(s)
    print("AndroidManifest.xml: разрешения добавлены")

plist = pathlib.Path("ios/Runner/Info.plist")
if plist.exists():
    s = plist.read_text()
    extra = ""
    if "NSLocationWhenInUseUsageDescription" not in s:
        extra += (
            "\t<key>NSLocationWhenInUseUsageDescription</key>\n"
            "\t<string>Чтобы показать происшествия рядом и отправить SOS с вашими координатами</string>\n"
        )
    if "NSAppTransportSecurity" not in s:
        extra += (
            "\t<key>NSAppTransportSecurity</key>\n"
            "\t<dict>\n\t\t<key>NSAllowsArbitraryLoads</key>\n\t\t<true/>\n\t</dict>\n"
        )
    idx = s.rfind("</dict>")
    plist.write_text(s[:idx] + extra + s[idx:])
    print("Info.plist: геопозиция и http разрешены")
PY

flutter pub get
echo "Готово. Запуск: flutter run --dart-define=API_URL=http://10.0.2.2:8001"
