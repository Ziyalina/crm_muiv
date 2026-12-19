"""Общий контекст шаблонов: главное меню, имя автора, счётчики для панели."""
from django.conf import settings

# Пункты верхнего меню публичной части (10 пунктов)
MAIN_MENU = [
    ("portal:home", "Главная"),
    ("portal:programs", "Программы"),
    ("portal:categories", "Направления"),
    ("portal:about", "О центре"),
    ("portal:teachers", "Преподаватели"),
    ("portal:articles", "Статьи"),
    ("portal:payment_info", "Оплата и договор"),
    ("portal:faq", "Вопросы и ответы"),
    ("portal:contacts", "Контакты"),
    ("portal:feedback", "Обратная связь"),
]


def site_context(request):
    """Передаёт в каждый шаблон меню, название сайта и ФИО автора для подвала."""
    return {
        "MAIN_MENU": MAIN_MENU,
        "SITE_NAME": settings.SITE_NAME,
        "AUTHOR_NAME": settings.AUTHOR_NAME,
    }
