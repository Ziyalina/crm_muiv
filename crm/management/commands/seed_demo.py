"""
Заполнение базы тестовыми данными предметной области (не менее 10 записей на объект).
Запуск: python manage.py seed_demo  (повторный запуск с --reset очищает данные).
"""
import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from catalog.models import Program, ProgramCategory
from crm import services
from crm.models import Activity, Attachment, Client, Contract, Deal, DealStage, Lead, Payment, Source, Task
from portal.models import Article, Faq, FeedbackMessage

CATEGORIES = [
    ("Цифровые технологии", "it", "Программы по информационным системам, анализу данных и цифровизации бизнеса."),
    ("Экономика и финансы", "finance", "Бухгалтерский учёт, налоги, финансовый анализ."),
    ("Управление", "management", "Менеджмент, управление проектами и персоналом."),
    ("Право", "law", "Договорная работа, трудовое и корпоративное право."),
]

PROGRAMS = [
    ("it", "Бизнес-аналитика и визуализация данных", "bi-analytics", 72, 6, 38000),
    ("it", "Администрирование и доработка 1С:Предприятие", "1c-dev", 108, 9, 52000),
    ("it", "Python для анализа данных", "python-data", 144, 12, 64000),
    ("it", "Цифровой маркетинг и веб-аналитика", "digital-marketing", 72, 6, 36000),
    ("finance", "Бухгалтерский учёт и налогообложение", "accounting", 256, 16, 59000),
    ("finance", "Финансовый анализ предприятия", "fin-analysis", 72, 6, 34000),
    ("management", "Управление проектами", "project-management", 108, 8, 47000),
    ("management", "Управление персоналом", "hr-management", 260, 16, 61000),
    ("management", "Менеджмент в образовании", "edu-management", 256, 16, 55000),
    ("law", "Договорная работа в организации", "contracts-law", 72, 6, 32000),
    ("law", "Трудовое право для руководителей", "labour-law", 40, 4, 21000),
    ("it", "Информационная безопасность для пользователей", "infosec", 36, 3, 18000),
]

SOURCES = [("Сайт университета", "site", 60000), ("Входящий звонок", "phone", 15000),
           ("Контекстная реклама", "ads", 120000), ("Социальные сети", "social", 45000),
           ("Рекомендация выпускника", "referral", 0), ("Корпоративный клиент", "b2b", 30000),
           ("День открытых дверей", "event", 25000), ("E-mail рассылка", "email", 8000),
           ("Партнёрская площадка", "partner", 20000), ("Повторное обучение", "repeat", 0)]

STAGES = [("Новая", 10, False, False, "#64748b"), ("Консультация", 25, False, False, "#2563eb"),
          ("Подбор программы", 40, False, False, "#7c3aed"), ("Договор отправлен", 60, False, False, "#d97706"),
          ("Ожидание оплаты", 80, False, False, "#0891b2"), ("Оплачено", 100, True, True, "#16a34a"),
          ("Отказ", 0, True, False, "#dc2626")]

FIRST = ["Анна", "Мария", "Елена", "Ольга", "Дмитрий", "Сергей", "Андрей", "Наталья", "Ирина", "Павел",
         "Алексей", "Татьяна", "Юлия", "Максим", "Светлана", "Игорь", "Екатерина", "Роман"]
LAST = ["Иванова", "Смирнова", "Кузнецова", "Попова", "Соколов", "Лебедев", "Козлов", "Новикова", "Морозова",
        "Петров", "Волков", "Соловьёва", "Васильева", "Зайцев", "Павлова", "Семёнов", "Голубева", "Виноградов"]
COMPANIES = ["", "", "", "ООО «Техносервис»", "АО «Логистик-Центр»", "ГБОУ Школа № 1450", "ООО «Финэксперт»"]


class Command(BaseCommand):
    help = "Заполняет базу тестовыми данными CRM"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Удалить существующие данные перед загрузкой")

    def handle(self, *args, **opts):
        random.seed(2026)  # фиксированное зерно - одинаковые данные при каждом запуске
        if opts["reset"]:
            for model in (Attachment, Payment, Contract, Activity, Task, Deal, Lead, Client, Program, ProgramCategory,
                          Source, DealStage, Article, Faq, FeedbackMessage):
                model.objects.all().delete()
            User.objects.exclude(is_superuser=True).delete()
        now = timezone.now()

        # Пользователи трёх ролей
        admin, _ = User.objects.get_or_create(username="admin", defaults={
            "last_name": "Орлова", "first_name": "Марина", "patronymic": "Викторовна", "role": "admin",
            "position": "Руководитель центра продаж", "email": "admin@crm-demo.ru", "is_staff": True})
        admin.set_password("Admin2026!")
        admin.save()
        managers = []
        for i, (ln, fn, pn) in enumerate([("Котова", "Дарья", "Сергеевна"), ("Белов", "Артём", "Игоревич"),
                                         ("Фролова", "Ксения", "Андреевна")], 1):
            m, _ = User.objects.get_or_create(username=f"manager{i}", defaults={
                "last_name": ln, "first_name": fn, "patronymic": pn, "role": "manager",
                "position": "Менеджер по продажам", "email": f"manager{i}@crm-demo.ru", "phone": f"+7 495 000-10-0{i}"})
            m.set_password("Manager2026!")
            m.save()
            managers.append(m)

        for i, (name, slug, desc) in enumerate(CATEGORIES):
            ProgramCategory.objects.get_or_create(slug=slug, defaults={"name": name, "description": desc, "sort_order": i})
        for cat, title, slug, hours, weeks, price in PROGRAMS:
            Program.objects.get_or_create(slug=slug, defaults={
                "category": ProgramCategory.objects.get(slug=cat), "title": title,
                "short_description": f"Практико-ориентированная программа, {hours} ак. ч.",
                "description": f"Программа «{title}» рассчитана на специалистов, которым нужно быстро освоить "
                               f"современные инструменты. Обучение длится {weeks} недель, занятия проходят "
                               "по вечерам и в выходные, итоговая аттестация в форме защиты проекта.",
                "hours": hours, "duration_weeks": weeks, "price": Decimal(price),
                "start_date": (now + timedelta(days=random.randint(10, 80))).date(),
                "document": "Диплом о профессиональной переподготовке" if hours >= 250
                else "Удостоверение о повышении квалификации"})
        for name, code, cost in SOURCES:
            Source.objects.get_or_create(code=code, defaults={"name": name, "monthly_cost": cost})
        for i, (name, prob, final, success, color) in enumerate(STAGES):
            DealStage.objects.get_or_create(name=name, defaults={"sort_order": i, "probability": prob,
                                                                 "is_final": final, "is_success": success,
                                                                 "color": color})

        programs, sources, stages = list(Program.objects.all()), list(Source.objects.all()), list(DealStage.objects.all())

        # Клиенты, обращения и сделки за последние полгода
        for i in range(54):
            created = now - timedelta(days=random.randint(1, 180), minutes=random.randint(0, 600))
            name = f"{LAST[i % len(LAST)]} {FIRST[(i * 7) % len(FIRST)]}"
            phone = f"+7 9{random.randint(10, 99)} {random.randint(100, 999)}-{random.randint(10, 99)}-{random.randint(10, 99)}"
            manager = managers[i % 3]
            lead = Lead.objects.create(name=name, phone=phone, email=f"client{i}@example.ru",
                                       program=random.choice(programs), source=random.choice(sources),
                                       manager=manager, created_at=created,
                                       comment=random.choice(["Интересует вечерний формат", "Нужна оплата частями",
                                                              "Обучение за счёт работодателя", ""]))
            if i % 6 == 5:
                continue  # часть обращений остаётся новыми
            lead.first_contact_at = created + timedelta(minutes=random.choice([5, 12, 20, 45, 90, 240]))
            lead.status = Lead.Status.IN_WORK
            lead.save()
            if i % 6 == 4:
                continue
            client = Client.objects.create(full_name=name, phone=phone, email=lead.email, source=lead.source,
                                           manager=manager, created_at=created,
                                           company=COMPANIES[i % len(COMPANIES)],
                                           kind="company" if COMPANIES[i % len(COMPANIES)] else "person")
            lead.client, lead.status = client, Lead.Status.CONVERTED
            lead.save()
            stage = stages[i % len(stages)]
            deal = Deal.objects.create(title=f"{lead.program} - {name}", client=client, program=lead.program,
                                       manager=manager, stage=stage, lead=lead, created_at=created,
                                       seats=3 if client.kind == "company" else 1,
                                       discount=random.choice([0, 0, 5, 10]),
                                       expected_close=(created + timedelta(days=20)).date(),
                                       lost_reason="Высокая цена" if not stage.is_success and stage.is_final else "")
            if stage.is_final:
                Deal.objects.filter(pk=deal.pk).update(closed_at=created + timedelta(days=random.randint(5, 25)))
            for kind, text in [("call", "Первичная консультация, уточнены цели обучения"),
                               ("email", "Направлено описание программы и учебный план")]:
                Activity.objects.create(deal=deal, kind=kind, text=text, author=manager,
                                        created_at=created + timedelta(hours=1))
            Task.objects.create(title=f"Перезвонить: {name}", deal=deal, assignee=manager,
                                priority=random.choice(["high", "normal", "low"]),
                                due_date=now + timedelta(hours=random.randint(-30, 72)), is_done=stage.is_final)
            if stage.sort_order >= 3 and not (stage.is_final and not stage.is_success):
                contract = services.create_contract(deal, parts=random.choice([1, 2, 3]))
                contract.status = Contract.Status.SIGNED if stage.sort_order >= 4 else Contract.Status.SENT
                contract.save()
                if stage.is_success:
                    contract.payments.update(status=Payment.Status.PAID,
                                             paid_date=(created + timedelta(days=random.randint(5, 25))).date())
                else:
                    first = contract.payments.first()
                    if first and i % 2:
                        first.status = Payment.Status.OVERDUE
                        first.save()

        # Клиент с учётной записью для демонстрации личного кабинета
        cl_user, _ = User.objects.get_or_create(username="client", defaults={
            "last_name": "Миронова", "first_name": "Ольга", "patronymic": "Павловна", "role": "client",
            "email": "client@crm-demo.ru", "phone": "+7 916 555-12-34"})
        cl_user.set_password("Client2026!")
        cl_user.save()
        demo_client = Client.objects.exclude(deals__contract__isnull=True).first()
        if demo_client:
            demo_client.user, demo_client.full_name = cl_user, cl_user.full_name()
            demo_client.save()

        # Файлы клиентов: небольшие текстовые заглушки документов в папке media
        from django.core.files.base import ContentFile
        for n, cl in enumerate(Client.objects.all()[:12]):
            title = ["Заявление о зачислении", "Копия диплома", "Согласие на обработку ПДн"][n % 3]
            att = Attachment(client=cl, title=title, uploaded_by=cl.manager)
            att.file.save(f"doc_{cl.pk}_{n}.pdf", ContentFile(b"%PDF-1.4 demo"), save=True)

        articles = [("Как выбрать программу повышения квалификации", "kak-vybrat-programmu"),
                    ("Налоговый вычет за обучение: порядок получения", "nalogovyj-vychet"),
                    ("Обучение сотрудников за счёт работодателя", "obuchenie-za-schet-rabotodatelya"),
                    ("Чем переподготовка отличается от повышения квалификации", "perepodgotovka-ili-povyshenie"),
                    ("Открыт набор на программы зимнего потока", "nabor-zimnij-potok"),
                    ("Онлайн-формат: как устроены занятия", "online-format"),
                    ("Оплата обучения частями: условия", "oplata-chastyami"),
                    ("Документы для зачисления на программу", "dokumenty-dlya-zachisleniya"),
                    ("Итоговая аттестация: защита проекта", "itogovaya-attestaciya"),
                    ("Корпоративное обучение: как оформить заявку", "korporativnoe-obuchenie")]
        for i, (title, slug) in enumerate(articles):
            Article.objects.get_or_create(slug=slug, defaults={
                "title": title, "lead": f"{title}. Разбираем основные вопросы слушателей.",
                "text": "Материал подготовлен специалистами центра по результатам консультаций слушателей.\n\n"
                        "В статье описан порядок действий, необходимые документы и сроки. Если остались "
                        "вопросы, воспользуйтесь формой обратной связи или оставьте заявку на странице программы.",
                "published_at": now - timedelta(days=i * 9)})
        faqs = [("Кто может поступить на программу?", "Лица со средним профессиональным или высшим образованием, а также студенты."),
                ("Какой документ выдаётся?", "Удостоверение о повышении квалификации или диплом о переподготовке установленного образца."),
                ("Можно ли оплатить обучение частями?", "Да, по графику из 2-6 платежей, который фиксируется в договоре."),
                ("Как оформить договор?", "Менеджер формирует договор в CRM, он появляется в личном кабинете."),
                ("Может ли оплатить работодатель?", "Да, договор заключается с организацией, оплата по счёту."),
                ("Сколько длятся занятия?", "От 3 до 16 недель в зависимости от программы."),
                ("Есть ли вступительные испытания?", "Нет, зачисление проводится по документам."),
                ("Можно ли вернуть деньги?", "Возврат производится пропорционально неоказанным услугам по заявлению."),
                ("Как получить налоговый вычет?", "Центр выдаёт справку об оплате образовательных услуг для налогового органа."),
                ("Как связаться с менеджером?", "Через форму обратной связи или по телефону, указанному в договоре.")]
        for i, (q, a) in enumerate(faqs):
            Faq.objects.get_or_create(question=q, defaults={"answer": a, "sort_order": i})
        for i in range(10):
            FeedbackMessage.objects.create(name=FIRST[i], email=f"user{i}@example.ru",
                                           topic=random.choice(FeedbackMessage.Topic.values),
                                           text="Подскажите, пожалуйста, есть ли места в ближайшей группе и можно ли оплатить частями?",
                                           created_at=now - timedelta(days=i), is_processed=i > 3)
        self.stdout.write(self.style.SUCCESS(
            f"Готово: клиентов {Client.objects.count()}, обращений {Lead.objects.count()}, "
            f"сделок {Deal.objects.count()}, договоров {Contract.objects.count()}"))
