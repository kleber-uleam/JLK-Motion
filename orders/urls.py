from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),
    path("pedido/<int:pk>/confirmado/", views.confirmation, name="confirmation"),
    path("mis-pedidos/", views.order_history, name="history"),
    path("mis-pedidos/<int:pk>/", views.order_detail, name="detail"),
]
