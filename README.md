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

- 컨테이너 시작 시 `migrate`가 자동 실행되고, 정적 파일(admin·Swagger)은 whitenoise가 서빙한다
- 서버·인프라 세부 사항은 인프라 담당에게 문의

### 절차

| 작업 | 명령 |
|------|------|
| 최초 1회 | `cp .env.example .env` 후 값 채우기 + `COMPOSE_FILE=docker-compose.prod.yml` 주석 해제 |
| 배포·재배포 | `git pull && sudo docker compose up -d --build` |
| .env 변경 반영 | `sudo docker compose up -d` (컨테이너 재생성 - `restart`만으로는 미반영) |
| 로그 | `sudo docker compose logs -f haedal-be` |
| 확인 | `curl -s -o /dev/null -w '%{http_code}' https://<도메인>/api/schema/` → `200` |
| 관리자 계정 생성 | `sudo docker compose exec haedal-be python manage.py createsuperuser` |
