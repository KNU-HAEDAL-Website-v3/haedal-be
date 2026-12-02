# haedal-be

해달 홈페이지 백엔드 (Django + DRF). API 문서: `/api/docs/` (Swagger), `/api/schema/` (OpenAPI)

## 로컬 개발

사전 준비: Python 3.13+, Docker

```bash
# 1. MySQL 띄우기 (최초 1회 이후엔 데이터 재사용)
docker compose up -d

# 2. 환경변수 - .env.example 참고. 최소: DJANGO_SECRET_KEY, DJANGO_DEBUG=True, DB_NAME=haedal, DB_USER=haedal, DB_PASSWORD=haedal-local-password
#    (DJANGO_DEBUG가 False면 정적 파일 manifest가 없어 admin이 500)
cp .env.example .env

# 3. 의존성 설치·마이그레이션·실행
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

- settings 테스트: `python -m unittest tests.test_settings` (DB 불필요)
- 종료: `docker compose down` (데이터 유지) / DB 초기화: `docker compose down -v`

## 운영 배포 (해달 서버)

- 구조: Cloudflare Tunnel → nginx(`0-haedal-infra`) → 외부 도커 네트워크 `ngx_to_srv` → `haedal-be:8000` (gunicorn) → `haedal-db` (MySQL 8.4)
- TLS는 Cloudflare가 종단, 앱 컨테이너는 호스트 포트를 열지 않는다. MySQL은 서버 루프백 `127.0.0.1:13306`만
- 컨테이너 시작 시 `migrate`가 자동 실행되고, 정적 파일(admin·Swagger)은 whitenoise가 서빙한다
- 인프라 소유: `0-haedal-infra`는 인프라 담당 관리 - nginx 설정 변경은 협의 후, 서버 안내는 `/opt/haedal/SERVER-GUIDE.md`

### 절차

| 작업 | 명령 |
|------|------|
| 최초 1회 | `cp .env.example .env` 후 값 채우기 + `COMPOSE_FILE=docker-compose.prod.yml` 주석 해제 |
| 배포·재배포 | `git pull && sudo docker compose up -d --build` |
| .env 변경 반영 | `sudo docker compose up -d` (컨테이너 재생성 - `restart`만으로는 미반영) |
| 로그 | `sudo docker compose logs -f haedal-be` |
| 확인 | `curl -s -o /dev/null -w '%{http_code}' https://<도메인>/api/schema/` → `200` |
| 관리자 계정 생성 | `sudo docker compose exec haedal-be python manage.py createsuperuser` |
| DB 접속 | DBeaver 등 → SSH 터널(해달 서버) → `localhost:13306`, 사용자 `.env`의 `DB_USER`/`DB_PASSWORD` |
| nginx 설정 변경 후 | `sudo docker exec nginx nginx -t && sudo docker exec nginx nginx -s reload` |

### nginx 설정 (인프라 담당에게 전달)

`/opt/haedal/0-haedal-infra/nginx/conf.d/haedal-api.conf` 예시:

```nginx
server {
    listen 80;
    server_name <도메인>;

    location / {
        proxy_pass http://haedal-be:8000;   # 컨테이너명이 곧 호스트명 (ngx_to_srv 네트워크)
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $http_x_forwarded_proto;   # Cloudflare가 넘긴 https 여부
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

`<도메인>`은 `.env`의 `DJANGO_ALLOWED_HOSTS`에도 넣어야 한다 (없으면 400).

### 환경변수 (.env)

| 키 | 필수 | 기본값 | 설명 |
|----|------|--------|------|
| `COMPOSE_FILE` | 권장(운영) | - | `docker-compose.prod.yml` - `-f` 생략용 |
| `DJANGO_SECRET_KEY` | 필수 | - | 운영용은 새로 생성: `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DJANGO_DEBUG` | 선택 | `False` | 운영에서 켜지 말 것 |
| `DJANGO_ALLOWED_HOSTS` | 필수(운영) | `127.0.0.1,localhost` | 쉼표 구분 |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | 선택 | - | admin 로그인용, 예: `https://<도메인>` |
| `DJANGO_CORS_ORIGINS` | 필수(운영) | `http://localhost:3000` | 프론트엔드 오리진, 쉼표 구분 |
| `DB_HOST` / `DB_PORT` | 로컬 | `localhost` / `3306` | 운영 compose는 `db:3306`으로 고정 주입 |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` | 필수 | - | 앱과 MySQL 컨테이너 양쪽에 사용 |
| `DB_ROOT_PASSWORD` | 필수(운영) | - | MySQL root 비밀번호 |

### 주의

- `docker compose down -v`는 **DB 볼륨까지 삭제**한다. DB만 초기화할 때도 이름을 확인하고 지울 것: `sudo docker volume ls`
- `DB_NAME`/`DB_USER`/`DB_PASSWORD`는 MySQL 볼륨이 **처음 만들어질 때만** 적용된다. 이후 `.env`에서 바꾸면 앱이 접속하지 못하므로, 비밀번호 변경은 MySQL 안에서 `ALTER USER` 후 `.env`를 맞춘다
- `DB_NAME`/`DB_USER`/`DB_PASSWORD`/`DB_ROOT_PASSWORD`가 비어 있으면 `docker compose`가 시작 전에 중단된다. 그 전에 빈 값으로 이미 기동한 적이 있다면 볼륨에 앱 사용자가 없으므로 DB 볼륨을 지우고 다시 띄워야 한다
- 비밀번호에 `$` 문자는 피할 것 - compose가 변수로 해석해 앱과 DB가 다른 값을 쓰게 될 수 있다
- `ngx_to_srv` 네트워크가 없으면 기동 실패 → `0-haedal-infra`의 nginx를 먼저 띄울 것
