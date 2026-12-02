# API 문서(Swagger UI) 설정 및 공유 가이드

HAEDAL 백엔드의 API 문서를 drf-spectacular(OpenAPI 3)로 만들고, 프론트엔드 엔지니어에게 공유하는 방법을 정리한 문서입니다.

---

## 1. 현재 적용된 설정

### 패키지

```powershell
pip install drf-spectacular
```

### `config/settings.py`

```python
INSTALLED_APPS = [
    "rest_framework",
    "drf_spectacular",
    # ... Django 기본 앱, accounts, books, loans
]

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "HAEDAL API",
    "DESCRIPTION": "HAEDAL 웹사이트 백엔드 API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,  # Swagger UI 목록에 schema 엔드포인트 자체를 숨김
}
```

> **주의:** `INSTALLED_APPS`에 `"rest_framework"`를 두 번 넣으면
> `ImproperlyConfigured: Application labels aren't unique, duplicates: rest_framework` 오류가 납니다.
> 앱은 한 번씩만 등록하세요.

### `config/urls.py`

```python
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # ... admin, accounts, books, loans
]
```

### 문서 주소 (로컬)

| 용도 | 주소 |
|---|---|
| Swagger UI | http://127.0.0.1:8000/api/docs/ |
| ReDoc | http://127.0.0.1:8000/api/redoc/ |
| OpenAPI 스키마(YAML) | http://127.0.0.1:8000/api/schema/ |

스키마 검증:

```powershell
python manage.py spectacular --validate --file schema.yml
```

---

## 2. 프론트엔드에 문서를 공유하는 방법

지금 설정은 **내 PC에서만** 문서가 열립니다.

- `ALLOWED_HOSTS = ["127.0.0.1", "localhost"]`라서 다른 주소로 들어온 요청은 400 오류로 막힙니다.
- `runserver`는 기본적으로 `127.0.0.1`에서만 요청을 받습니다.

아래 세 가지 중 상황에 맞는 방법을 고르세요. 보통 **개발 중에는 A나 C, 배포 후에는 B**를 씁니다.

### A. 같은 네트워크에서 내 개발 서버 공유 (가장 빠름)

1. `ALLOWED_HOSTS`를 `.env`에서 받도록 변경합니다. (`config/settings.py`)

   ```python
   ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")
   ```

   `.env`:

   ```
   DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,192.168.0.15
   ```

   `192.168.0.15` 자리에는 `ipconfig`로 확인한 내 PC의 IP를 넣습니다.

2. 모든 네트워크 인터페이스에서 요청을 받도록 실행합니다.

   ```powershell
   python manage.py runserver 0.0.0.0:8000
   ```

3. 프론트엔드 엔지니어는 `http://192.168.0.15:8000/api/docs/`로 접속합니다.

- 처음 실행할 때 Windows 방화벽 팝업이 뜨면 "개인 네트워크 허용"을 선택합니다.
- 내 PC가 켜져 있고 서버가 실행 중일 때만 접속됩니다.

### B. 배포 서버에 문서 공개 (팀 상시 공유용)

- `ALLOWED_HOSTS`에 배포 도메인(예: `api.haedal.xxx`)을 넣으면 `https://도메인/api/docs/`로 접속할 수 있습니다.
- `DEBUG=False`여도 괜찮습니다. Swagger UI 화면 파일은 CDN에서 불러오므로 `collectstatic`이 필요 없습니다.
  서버가 외부 CDN에 접근할 수 없는 환경이라면 `drf-spectacular[sidecar]`를 사용합니다.
- 누가 문서를 볼 수 있게 할지 정합니다.

  ```python
  SPECTACULAR_SETTINGS = {
      # ...
      # 기본값은 공개(AllowAny)
      # 관리자 계정으로 로그인한 사람만 보게 하려면:
      "SERVE_PERMISSIONS": ["rest_framework.permissions.IsAdminUser"],
  }
  ```

- 운영 환경에서 문서를 완전히 숨기려면 `DEBUG`일 때만 docs 경로를 등록합니다.

  ```python
  from django.conf import settings

  if settings.DEBUG:
      urlpatterns += [
          path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
          path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
      ]
  ```

### C. 스키마 파일만 전달 (서버 없이)

```powershell
python manage.py spectacular --file schema.yml
```

- 만든 `schema.yml`을 저장소에 커밋하거나 직접 전달합니다.
- 프론트엔드에서는 다음처럼 활용할 수 있습니다.
  - [Swagger Editor](https://editor.swagger.io)에 붙여 넣어 문서로 보기
  - `openapi-typescript`, `orval` 같은 도구로 TypeScript 타입과 API 클라이언트 자동 생성

---

## 3. 함께 챙길 설정

### 3-1. CORS (프론트엔드가 브라우저에서 API를 호출할 때 필요)

Swagger 문서 페이지는 API와 같은 주소에서 열리므로 CORS가 필요 없습니다.
하지만 프론트엔드 개발 서버(예: `http://localhost:3000`)에서 API를 호출하면 브라우저가 요청을 막습니다.

```powershell
pip install django-cors-headers
```

```python
INSTALLED_APPS = [
    # ...
    "corsheaders",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",  # CommonMiddleware보다 위에 둡니다
    "django.middleware.security.SecurityMiddleware",
    # ...
]

CORS_ALLOWED_ORIGINS = os.getenv(
    "DJANGO_CORS_ORIGINS", "http://localhost:3000"
).split(",")
```

### 3-2. 프론트엔드가 쓰기 좋은 문서로 다듬기

```python
SPECTACULAR_SETTINGS = {
    # ...
    "COMPONENT_SPLIT_REQUEST": True,   # 요청/응답 스키마 분리 → 타입 생성이 정확해짐
    "SWAGGER_UI_SETTINGS": {
        "persistAuthorization": True,  # 새로고침해도 입력한 인증 토큰 유지
        "filter": True,                # 엔드포인트 검색창 표시
    },
}
```

뷰에는 `@extend_schema`로 설명, 그룹, 예시를 붙입니다.

```python
from drf_spectacular.utils import extend_schema, OpenApiExample

@extend_schema(
    summary="도서 목록 조회",
    tags=["books"],
    responses=BookSerializer(many=True),
)
def list(self, request): ...
```

- `APIView`, `GenericAPIView`, `ViewSet`에 `serializer_class`가 있으면 문서가 자동으로 만들어집니다.
- 함수형 뷰이거나 요청/응답 형식을 따로 적고 싶을 때 `@extend_schema`를 사용합니다.

---

## 4. 참고 사항

- **문서가 비어 있는 경우:** `accounts`, `books`, `loans`의 `urls.py`에 엔드포인트가 없으면 문서에도 아무것도 나오지 않습니다.
- **`staticfiles.W004` 경고:** `STATICFILES_DIRS`에 적힌 `static/` 폴더가 없어서 나오는 경고입니다. 폴더를 만들거나 설정에서 빼면 사라집니다. 서버 실행에는 영향이 없습니다.
- **`requirements.txt` 정리:**
  - PowerShell에서 `pip freeze > requirements.txt`로 만들면 UTF-16으로 저장됩니다. 대신 `pip freeze | Out-File -Encoding utf8 requirements.txt`를 사용하세요.
  - 전역 Python에서 `pip freeze`를 하면 이 프로젝트와 관계없는 패키지(fastapi, pandas, selenium 등)까지 들어갑니다. 프로젝트용 가상환경에서 필요한 패키지만 설치한 뒤 만드세요.

    ```powershell
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install django djangorestframework drf-spectacular python-dotenv
    pip freeze | Out-File -Encoding utf8 requirements.txt
    ```
