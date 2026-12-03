"""Изолированные проверки: python manage.py test --settings=pcshop.test_settings"""

from .settings import *  # noqa: F403

# Тесты не подключаются к рабочему PostgreSQL и не меняют его данные.
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
SECRET_KEY = "test-only-key-not-for-running-the-site"
DEBUG = False
USE_HTTPS = False
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
TELEGRAM_BOT_TOKEN = ""
TELEGRAM_CHAT_ID = ""
