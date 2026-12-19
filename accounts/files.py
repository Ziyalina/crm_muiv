"""Работа с файловой системой: проверка и сохранение загружаемых документов."""
import os

from django.conf import settings
from django.core.exceptions import ValidationError


def validate_upload(uploaded):
    """Проверяет расширение и размер файла до сохранения на диск."""
    ext = os.path.splitext(uploaded.name)[1].lower()
    if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise ValidationError(f"Недопустимый тип файла {ext}. Разрешены: "
                              + ", ".join(settings.ALLOWED_UPLOAD_EXTENSIONS))
    if uploaded.size > settings.FILE_UPLOAD_MAX_MEMORY_SIZE:
        raise ValidationError("Файл больше 10 МБ")
    return uploaded
