"""
Автоматические тесты веб-сервиса (модульные и интеграционные).
Запуск: python manage.py test tests
"""
from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from crm import services
from crm.models import Contract, Deal, DealStage, Lead


class BaseCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", reset=True, verbosity=0)

    def login(self, username, password):
        self.assertTrue(self.client.login(username=username, password=password))


class PublicPagesTest(BaseCase):
    """Смоук-тест: все публичные страницы открываются без авторизации."""

    def test_public_pages(self):
        names = ["home", "programs", "categories", "about", "teachers", "articles", "payment_info", "faq",
                 "contacts", "feedback", "help"]
        for name in names:
            with self.subTest(page=name):
                resp = self.client.get(reverse(f"portal:{name}"))
                self.assertEqual(resp.status_code, 200)
                self.assertContains(resp, "crumbs")              # хлебные крошки на каждой странице
                self.assertContains(resp, "Зияфутдинова")        # ФИО автора в подвале

    def test_application_creates_lead(self):
        program = Deal.objects.first().program
        before = Lead.objects.count()
        resp = self.client.post(reverse("portal:program_detail", args=[program.slug]),
                                {"name": "Тест", "phone": "+7 900 123-45-67", "program": program.pk, "agree": "on"})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Lead.objects.count(), before + 1)
        self.assertIsNotNone(Lead.objects.first().manager)      # менеджер назначен автоматически

    def test_bad_phone_rejected(self):
        program = Deal.objects.first().program
        resp = self.client.post(reverse("portal:program_detail", args=[program.slug]),
                                {"name": "Тест", "phone": "abc", "program": program.pk, "agree": "on"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Укажите телефон")


class AccessTest(BaseCase):
    """Разграничение доступа по ролям."""

    def test_anonymous_redirected(self):
        resp = self.client.get(reverse("crm:dashboard"))
        self.assertEqual(resp.status_code, 302)

    def test_client_cannot_open_crm(self):
        self.login("client", "Client2026!")
        self.assertEqual(self.client.get(reverse("crm:dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("panel:dashboard")).status_code, 403)

    def test_manager_cannot_open_panel(self):
        self.login("manager1", "Manager2026!")
        self.assertEqual(self.client.get(reverse("panel:users")).status_code, 403)

    def test_manager_sees_only_own_deals(self):
        self.login("manager1", "Manager2026!")
        other = Deal.objects.exclude(manager__username="manager1").first()
        self.assertEqual(self.client.get(reverse("crm:deal_detail", args=[other.pk])).status_code, 403)

    def test_role_pages(self):
        pages = {
            ("client", "Client2026!"): ["accounts:cabinet", "accounts:deals", "accounts:contracts",
                                        "accounts:payments", "accounts:documents", "accounts:profile"],
            ("manager1", "Manager2026!"): ["crm:dashboard", "crm:leads", "crm:deals", "crm:clients", "crm:tasks",
                                           "crm:lead_create", "crm:deal_create"],
            ("admin", "Admin2026!"): ["panel:dashboard", "panel:users", "panel:programs", "panel:directories",
                                      "panel:feedback", "panel:reports", "panel:user_create"],
        }
        for (user, pwd), names in pages.items():
            self.client.logout()
            self.login(user, pwd)
            for name in names:
                with self.subTest(user=user, page=name):
                    self.assertEqual(self.client.get(reverse(name)).status_code, 200)


class BusinessLogicTest(BaseCase):
    """Проверка расчётов и сценариев воронки."""

    def test_deal_amount_with_discount(self):
        deal = Deal.objects.first()
        deal.seats, deal.discount = 2, 10
        deal.save()
        self.assertEqual(deal.amount, (deal.program.price * 2 * Decimal("0.9")).quantize(Decimal("0.01")))

    def test_convert_and_contract(self):
        manager = User.objects.get(username="manager1")
        lead = Lead.objects.filter(status=Lead.Status.NEW).exclude(program=None).first()
        deal = services.convert_lead(lead, manager)
        self.assertEqual(deal.stage, DealStage.objects.first())
        contract = services.create_contract(deal, parts=3)
        self.assertEqual(contract.payments.count(), 3)
        self.assertAlmostEqual(float(sum(p.amount for p in contract.payments.all())), float(deal.amount), delta=0.05)

    def test_lost_requires_reason(self):
        self.login("admin", "Admin2026!")
        deal = Deal.objects.filter(stage__is_final=False).first()
        lost = DealStage.objects.get(is_final=True, is_success=False)
        resp = self.client.post(reverse("crm:deal_move", args=[deal.pk]), {"stage": lost.pk},
                                HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(resp.status_code, 400)

    def test_exports(self):
        self.login("admin", "Admin2026!")
        for kind in ["funnel", "sources", "managers", "debts"]:
            for fmt in ["xlsx", "docx"]:
                resp = self.client.get(reverse("panel:reports") + f"?kind={kind}&format={fmt}")
                self.assertEqual(resp.status_code, 200)
                self.assertIn("attachment", resp["Content-Disposition"])
        contract = Contract.objects.first()
        self.assertEqual(self.client.get(reverse("crm:contract_docx", args=[contract.pk])).status_code, 200)
