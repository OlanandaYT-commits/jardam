from django.urls import path

from .views import LoginView, LogoutView, MeView, RefreshView, RegisterView, SmsLoginView

app_name = "accounts"

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("sms/", SmsLoginView.as_view(), name="sms-login"),
    path("me/", MeView.as_view(), name="me"),
    path("refresh/", RefreshView.as_view(), name="refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
]
