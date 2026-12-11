#!/bin/sh
# На бесплатном Render нет консоли, поэтому миграции и демо-данные — при старте.
# Обе команды безопасно повторять.
set -e
python manage.py migrate --noinput
python manage.py flushexpiredtokens
# seed_demo печатает код входа — в логи он попадать не должен.
python manage.py seed_demo >/dev/null
# Один процесс с потоками: счётчики лимитов лежат в памяти процесса.
exec gunicorn jardam.wsgi:application --bind "0.0.0.0:${PORT:-10000}" --workers 1 --threads 8 --access-logfile -
