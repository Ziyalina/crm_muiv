"""
Точка входа веб-сервиса «Центр продаж образовательных услуг» (CRM).
Автор: Зияфутдинова Алина Аликовна.

Запуск:  python main.py            - применить миграции и запустить сервер на http://127.0.0.1:8000
         python main.py --demo     - то же, с загрузкой тестовых данных
"""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import call_command
    import django

    django.setup()
    call_command("migrate", interactive=False, verbosity=0)   # создание/обновление таблиц БД
    if "--demo" in sys.argv:
        call_command("seed_demo", reset=True)                  # тестовые данные
    port = os.environ.get("PORT", "8000")
    call_command("runserver", f"127.0.0.1:{port}", use_reloader=False)


if __name__ == "__main__":
    main()
