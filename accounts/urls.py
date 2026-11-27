from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("registro/", views.RegisterView.as_view(), name="register"),
    path("login/", views.JLKLoginView.as_view(), name="login"),
    path("logout/", views.JLKLogoutView.as_view(), name="logout"),
]
