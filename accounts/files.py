"""Работа с файловой системой: проверка и сохранение загружаемых документов."""

import os

from django.conf import settings
from django.core.exceptions import ValidationError


def validate_upload(uploaded):
    """Проверяет расширение и размер файла до сохранения на диск."""
    ext = os.path.splitext(uploaded.name)[1].lower()
    if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise ValidationError(
            f"Недопустимый тип файла {ext}. Разрешены: "
            + ", ".join(settings.ALLOWED_UPLOAD_EXTENSIONS)
        )
    if uploaded.size > settings.FILE_UPLOAD_MAX_MEMORY_SIZE:
        raise ValidationError("Файл больше 10 МБ")
    return uploaded


def folder_usage(subfolder=""):
    """Подсчитывает число файлов и занятый объём в папке media (для раздела «Справочники» панели администратора)."""
    root = os.path.join(settings.MEDIA_ROOT, subfolder)
    files, size = 0, 0
    for dirpath, _dirs, names in os.walk(root):
        for name in names:
            files += 1
            size += os.path.getsize(os.path.join(dirpath, name))
    return {"files": files, "size_mb": round(size / 1024 / 1024, 2)}
