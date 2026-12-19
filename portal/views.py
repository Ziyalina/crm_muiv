"""Представления публичной части сайта (доступны без авторизации)."""
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from catalog.models import Program, ProgramCategory
from crm.services import register_lead
from portal.forms import ApplicationForm, FeedbackForm
from portal.models import Article, Faq


def crumbs(*items):
    """Формирует «хлебные крошки»: первая всегда «Главная», далее пары (название, адрес)."""
    return [("Главная", "/")] + list(items)


def home(request):
    """Главная страница: ближайшие старты, направления и свежие статьи."""
    ctx = {
        "programs": Program.objects.filter(is_active=True).order_by("start_date")[:6],
        "categories": ProgramCategory.objects.annotate(n=Count("programs")),
        "articles": Article.objects.filter(is_published=True)[:3],
        "breadcrumbs": crumbs(),
    }
    return render(request, "portal/home.html", ctx)


def programs(request):
    """Каталог программ с поиском, фильтром по направлению и формату, постраничным выводом."""
    qs = Program.objects.filter(is_active=True).select_related("category")
    q = request.GET.get("q", "").strip()
    cat = request.GET.get("category", "")
    fmt = request.GET.get("format", "")
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(short_description__icontains=q))
    if cat:
        qs = qs.filter(category__slug=cat)
    if fmt:
        qs = qs.filter(study_format=fmt)
    page = Paginator(qs, 9).get_page(request.GET.get("page"))
    ctx = {"page": page, "q": q, "cat": cat, "fmt": fmt,
           "categories": ProgramCategory.objects.all(), "formats": Program.Format.choices,
           "breadcrumbs": crumbs(("Программы", None))}
    return render(request, "portal/programs.html", ctx)


def categories(request):
    """Список направлений обучения."""
    ctx = {"categories": ProgramCategory.objects.prefetch_related("programs"),
           "breadcrumbs": crumbs(("Направления", None))}
    return render(request, "portal/categories.html", ctx)


def program_detail(request, slug):
    """Карточка программы с формой заявки. Отправка формы создаёт обращение в CRM."""
    program = get_object_or_404(Program, slug=slug)
    form = ApplicationForm(request.POST or None, initial={"program": program})
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        register_lead(d["name"], d["phone"], d["email"], d["program"], d["comment"])
        messages.success(request, "Заявка принята. Менеджер свяжется с вами в течение 15 минут в рабочее время.")
        return redirect(program.get_absolute_url())
    ctx = {"program": program, "form": form,
           "breadcrumbs": crumbs(("Программы", "/programs/"), (program.title, None))}
    return render(request, "portal/program_detail.html", ctx)


def articles(request):
    """Список статей и новостей."""
    page = Paginator(Article.objects.filter(is_published=True), 6).get_page(request.GET.get("page"))
    return render(request, "portal/articles.html", {"page": page, "breadcrumbs": crumbs(("Статьи", None))})


def article_detail(request, slug):
    article = get_object_or_404(Article, slug=slug, is_published=True)
    ctx = {"article": article, "breadcrumbs": crumbs(("Статьи", "/articles/"), (article.title, None))}
    return render(request, "portal/article_detail.html", ctx)


def faq(request):
    return render(request, "portal/faq.html", {"items": Faq.objects.all(),
                                               "breadcrumbs": crumbs(("Вопросы и ответы", None))})


def feedback(request):
    """Форма обратной связи: сообщение сохраняется в БД и доступно в служебной админке /django-admin/."""
    form = FeedbackForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Спасибо! Сообщение отправлено, ответ придёт на указанный e-mail.")
        return redirect("portal:feedback")
    return render(request, "portal/feedback.html", {"form": form,
                                                    "breadcrumbs": crumbs(("Обратная связь", None))})


def static_page(template, title):
    """Фабрика простых информационных страниц (о центре, контакты, оплата и т.д.)."""

    def view(request):
        return render(request, template, {"title": title, "breadcrumbs": crumbs((title, None))})

    view.__name__ = template.replace("/", "_").replace(".html", "")
    return view


about = static_page("portal/about.html", "О центре")
teachers = static_page("portal/teachers.html", "Преподаватели")
payment_info = static_page("portal/payment_info.html", "Оплата и договор")
contacts = static_page("portal/contacts.html", "Контакты")
help_page = static_page("portal/help.html", "Справка по системе")
