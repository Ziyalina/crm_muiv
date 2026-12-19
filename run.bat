@echo off
rem Запуск веб-сервиса CRM на локальном компьютере (Windows).
rem Перед первым запуском: установить Python 3.11+ и PostgreSQL, создать базу crm_muiv.
chcp 65001 >nul
cd /d "%~dp0"
if not exist venv (
  python -m venv venv
  call venv\Scripts\activate
  pip install -r requirements.txt
) else (
  call venv\Scripts\activate
)
if "%CRM_DB_PASSWORD%"=="" set /p CRM_DB_PASSWORD=Пароль пользователя postgres:
python main.py --demo
pause
