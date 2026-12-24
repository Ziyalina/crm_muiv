"""
Настройки веб-сервиса «CRM продаж образовательных услуг».
Автор: Зияфутдинова Алина Аликовна.
Параметры подключения к PostgreSQL берутся из переменных окружения,
чтобы один и тот же код работал локально и на бесплатном хостинге.
"""
import os
from pathlib import Path

# Корневая папка проекта
BASE_DIR = Path(__file__).resolve().parent.parent

# Секретный ключ: на хостинге задаётся через переменную окружения
SECRET_KEY = os.environ.get("CRM_SECRET_KEY", "dev-key-zamenit-na-hostinge-7f3c1a9e")

# Режим отладки включается только явно
DEBUG = os.environ.get("CRM_DEBUG", "1") == "1"

ALLOWED_HOSTS = os.environ.get("CRM_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",")

# Подключённые приложения: стандартные модули Django и собственные модули проекта
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # собственные приложения
    "accounts",   # пользователи, роли, профиль
    "catalog",    # каталог образовательных программ
    "crm",        # обращения, сделки, задачи (модели договоров и платежей - заготовка для ВКР)
    "portal",     # публичная часть сайта
    "panel",      # панель администратора и отчёты
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                # общий контекст: меню, сведения об авторе для подвала
                "portal.context.site_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# База данных PostgreSQL. Параметры задаются переменными окружения CRM_DB_*
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("CRM_DB_NAME", "crm_muiv"),
        "USER": os.environ.get("CRM_DB_USER", "postgres"),
        "PASSWORD": os.environ.get("CRM_DB_PASSWORD", ""),
        "HOST": os.environ.get("CRM_DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("CRM_DB_PORT", "5432"),
    }
}

# Собственная модель пользователя с ролью
AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:after_login"
LOGOUT_REDIRECT_URL = "portal:home"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Локализация
LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Moscow"
USE_I18N = True
USE_TZ = True

# Статические и загружаемые файлы
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Ограничение размера загружаемых файлов (10 МБ)
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
ALLOWED_UPLOAD_EXTENSIONS = [".pdf", ".docx", ".jpg", ".jpeg", ".png"]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Сведения об авторе, выводятся в подвале и в справке
AUTHOR_NAME = "Зияфутдинова Алина Аликовна"
SITE_NAME = "Центр продаж образовательных услуг"
