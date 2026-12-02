#!/bin/sh
# 컨테이너 시작 시: DB 마이그레이션 적용 후 gunicorn 실행
set -e

python manage.py migrate --noinput

exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 3 \
    --timeout 60 \
    --access-logfile -
