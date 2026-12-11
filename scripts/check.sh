#!/usr/bin/env bash
# Автопроверка без ИИ. Использование: scripts/check.sh [backend] [web] [mobile]
# Без аргументов проверяет всё. Для backend нужен запущенный PostGIS.
set -uo pipefail

root=$(git rev-parse --show-toplevel)
# в git worktree своего venv нет — берём из основной папки
main_root=$(dirname "$(git -C "$root" rev-parse --path-format=absolute --git-common-dir)")
python="$root/.venv/bin/python"
[ -x "$python" ] || python="$main_root/.venv/bin/python"
[ -x "$python" ] || python=python3

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
failed=()

step() { # step "название" папка команда...
  local name=$1 dir=$2
  shift 2
  if (cd "$root/$dir" && "$@") >"$tmp/log" 2>&1; then
    echo "  ok    $name"
  else
    echo "  FAIL  $name"
    tail -n 30 "$tmp/log"
    failed+=("$name")
  fi
}

[ $# -gt 0 ] || set -- backend web mobile

for part in "$@"; do
  echo "== $part"
  case $part in
    backend)
      step "django check" backend "$python" manage.py check
      step "миграции созданы" backend "$python" manage.py makemigrations --check --dry-run
      step "тесты" backend "$python" manage.py test --noinput
      step "openapi.json свежий" backend sh -c \
        "'$python' manage.py spectacular --format openapi-json --file '$tmp/openapi.json' && diff -q '$tmp/openapi.json' ../docs/openapi.json"
      ;;
    web)
      [ -d "$root/web/node_modules" ] || step "npm ci" web npm ci
      step "типы API свежие" web sh -c \
        "npx openapi-typescript ../docs/openapi.json -o '$tmp/schema.d.ts' && diff -q '$tmp/schema.d.ts' src/api/schema.d.ts"
      step "тесты" web npm test
      step "сборка" web npm run build
      ;;
    mobile)
      if ! command -v flutter >/dev/null; then
        echo "  ПРОПУЩЕНО: Flutter не установлен"
        continue
      fi
      step "flutter pub get" mobile flutter pub get
      step "flutter analyze" mobile flutter analyze --no-fatal-infos
      step "flutter test" mobile flutter test
      ;;
    *)
      echo "неизвестная часть: $part"
      failed+=("$part")
      ;;
  esac
done

if [ ${#failed[@]} -gt 0 ]; then
  echo "Не прошло: ${failed[*]}"
  exit 1
fi
echo "Всё прошло."
