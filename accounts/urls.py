"""Маршруты входа, регистрации и личного кабинета."""
from django.contrib.auth import views as auth_views
from django.urls import path

from accounts import views

app_name = "accounts"

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("register/", views.register, name="register"),
    path("after-login/", views.after_login, name="after_login"),
    path("profile/", views.profile, name="profile"),
    path("cabinet/", views.cabinet, name="cabinet"),
    path("cabinet/deals/", views.my_deals, name="deals"),
    path("cabinet/contracts/", views.my_contracts, name="contracts"),
    path("cabinet/payments/", views.my_payments, name="payments"),
    path("cabinet/documents/", views.my_documents, name="documents"),
]
