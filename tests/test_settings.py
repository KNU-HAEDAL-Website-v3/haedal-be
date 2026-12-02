"""운영 배포용 settings 환경변수 처리 테스트.

settings는 import 시점에 환경변수를 읽으므로 케이스마다 깨끗한 자식 프로세스에서 로드한다.
DB 연결은 하지 않는다 (MySQL 없이 실행 가능).

실행: python -m unittest tests.test_settings -v
"""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_ENV = {
    "DJANGO_SECRET_KEY": "test",
    "DB_NAME": "haedal",
    "DB_USER": "haedal",
    "DB_PASSWORD": "pw",
}
PROBE = (
    "import json, django; django.setup(); from django.conf import settings as s; "
    "print(json.dumps({'hosts': s.ALLOWED_HOSTS, 'csrf': s.CSRF_TRUSTED_ORIGINS, "
    "'cors': s.CORS_ALLOWED_ORIGINS, "
    "'db': {k: s.DATABASES['default'][k] for k in ('ENGINE','HOST','PORT','NAME','USER')}, "
    "'charset': s.DATABASES['default']['OPTIONS']['charset'], "
    "'proxy': list(s.SECURE_PROXY_SSL_HEADER), 'static_root': str(s.STATIC_ROOT), "
    "'mw': s.MIDDLEWARE, 'templates': len(s.TEMPLATES)}))"
)


def run_settings(**overrides):
    env = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "config.settings",
        "PYTHONIOENCODING": "utf-8",  # Windows 기본 cp949 대신 UTF-8로 에러 메시지 출력
        **BASE_ENV,
        **overrides,
    }
    return subprocess.run(
        [sys.executable, "-c", PROBE], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8"
    )


class SettingsTest(unittest.TestCase):
    def load(self, **overrides):
        r = run_settings(**overrides)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_mysql_from_env(self):
        c = self.load(DB_HOST="db", DB_PORT="3307")
        self.assertEqual(
            c["db"],
            {"ENGINE": "django.db.backends.mysql", "HOST": "db", "PORT": "3307", "NAME": "haedal", "USER": "haedal"},
        )
        self.assertEqual(c["charset"], "utf8mb4")

    def test_db_defaults(self):
        c = self.load(DB_HOST="", DB_PORT="")  # 빈 값 = 미설정 취급
        self.assertEqual((c["db"]["HOST"], c["db"]["PORT"]), ("localhost", "3306"))

    def test_missing_db_password_fails_clearly(self):
        r = run_settings(DB_PASSWORD="")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("DB_PASSWORD가 .env에 설정되지 않았습니다.", r.stderr)

    def test_host_lists_trim_and_drop_empty(self):
        c = self.load(
            DJANGO_ALLOWED_HOSTS=" api.example.com , localhost,",
            DJANGO_CSRF_TRUSTED_ORIGINS="https://api.example.com,",
            DJANGO_CORS_ORIGINS="https://a.example.com, https://b.example.com",
        )
        self.assertEqual(c["hosts"], ["api.example.com", "localhost"])
        self.assertEqual(c["csrf"], ["https://api.example.com"])
        self.assertEqual(c["cors"], ["https://a.example.com", "https://b.example.com"])

    def test_host_defaults(self):
        c = self.load(DJANGO_ALLOWED_HOSTS="", DJANGO_CSRF_TRUSTED_ORIGINS="", DJANGO_CORS_ORIGINS="")
        self.assertEqual(c["hosts"], ["127.0.0.1", "localhost"])
        self.assertEqual(c["csrf"], [])
        self.assertEqual(c["cors"], ["http://localhost:3000"])

    def test_proxy_static_whitenoise(self):
        c = self.load()
        self.assertEqual(c["proxy"], ["HTTP_X_FORWARDED_PROTO", "https"])
        self.assertTrue(c["static_root"].endswith("staticfiles"))
        i = c["mw"].index("django.middleware.security.SecurityMiddleware")
        self.assertEqual(c["mw"][i + 1], "whitenoise.middleware.WhiteNoiseMiddleware")
        self.assertEqual(c["templates"], 1)


if __name__ == "__main__":
    unittest.main()
