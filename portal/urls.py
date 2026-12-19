"""Маршруты публичной части сайта."""
from django.urls import path

from portal import views

app_name = "portal"

urlpatterns = [
    path("", views.home, name="home"),
    path("programs/", views.programs, name="programs"),
    path("programs/<slug:slug>/", views.program_detail, name="program_detail"),
    path("categories/", views.categories, name="categories"),
    path("about/", views.about, name="about"),
    path("teachers/", views.teachers, name="teachers"),
    path("articles/", views.articles, name="articles"),
    path("articles/<slug:slug>/", views.article_detail, name="article_detail"),
    path("payment/", views.payment_info, name="payment_info"),
    path("faq/", views.faq, name="faq"),
    path("contacts/", views.contacts, name="contacts"),
    path("feedback/", views.feedback, name="feedback"),
    path("help/", views.help_page, name="help"),
]
