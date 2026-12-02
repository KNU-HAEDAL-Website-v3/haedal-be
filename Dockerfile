# ===== 1단계: 빌드 - mysqlclient(C 확장) 등을 wheel로 만든다 (컴파일 도구는 실행 이미지에 남기지 않음) =====
FROM python:3.13-slim AS build
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential default-libmysqlclient-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip wheel --no-cache-dir -r requirements.txt -w /wheels

# ===== 2단계: 실행 - MySQL 클라이언트 런타임 라이브러리만 담아 가볍게 =====
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
RUN apt-get update \
    && apt-get install -y --no-install-recommends libmariadb3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels

COPY . .
# settings가 import 시 필수 환경변수를 요구하므로 collectstatic에만 더미 값을 준다 (ENV로 이미지에 남기지 않음)
RUN DJANGO_SECRET_KEY=build-only DB_NAME=x DB_USER=x DB_PASSWORD=x python manage.py collectstatic --noinput \
    && chmod +x docker/entrypoint.sh \
    && useradd --create-home --uid 1000 app
# git에 실행 비트 없이 올라간 경우 대비해 chmod - 없으면 entrypoint 실행 실패

USER app
EXPOSE 8000
ENTRYPOINT ["/app/docker/entrypoint.sh"]
