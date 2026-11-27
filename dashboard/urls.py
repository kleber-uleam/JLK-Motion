from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("pedidos/", views.order_list, name="order_list"),
    path("pedidos/<int:pk>/", views.order_detail, name="order_detail"),
    path("productos/nuevo/", views.product_create, name="product_create"),
    path("productos/<int:pk>/editar/", views.product_update, name="product_update"),
    path("productos/<int:pk>/eliminar/", views.product_delete, name="product_delete"),
]
