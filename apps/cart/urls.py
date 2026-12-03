from django.urls import path

from . import views

app_name = "cart"

urlpatterns = [
    path("", views.detail, name="detail"),
    path("agregar/", views.add_item, name="add"),
    path("actualizar/", views.update_item, name="update"),
    path("quitar/", views.remove_item, name="remove"),
]
