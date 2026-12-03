from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.catalog.models import Category, Product, ProductSize, Size
from apps.orders.models import Order
from apps.orders.services import create_order

User = get_user_model()


class HistoryTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username="cliente", password="Clave12345!"
        )
        self.otro = User.objects.create_user(
            username="otra", password="Clave12345!"
        )
        self.categoria = Category.objects.create(name="Calzado", slug="calzado")
        self.talla = Size.objects.create(label="M", order=1)
        self.producto = Product.objects.create(
            name="Runner Pro",
            slug="runner-pro",
            description="Zapatilla de competición.",
            price=Decimal("89.90"),
            category=self.categoria,
        )
        self.variante = ProductSize.objects.create(
            product=self.producto, size=self.talla, stock=10
        )

    def login(self, usuario=None):
        usuario = usuario or self.usuario
        self.assertTrue(
            self.client.login(username=usuario.username, password="Clave12345!")
        )

    def crear_pedido(self, usuario=None, cantidad=1, cuando=None):
        pedido = create_order(
            user=usuario or self.usuario,
            cart={self.variante.pk: cantidad},
            data={
                "full_name": "Ana Pérez",
                "phone": "0999999999",
                "address": "Av. Siempre Viva 123",
            },
        )
        if cuando is not None:
            Order.objects.filter(pk=pedido.pk).update(created_at=cuando)
            pedido.refresh_from_db()
        return pedido

    def test_mis_pedidos_requiere_login(self):
        response = self.client.get("/mis-pedidos/")

        self.assertRedirects(
            response,
            "/cuentas/login/?next=/mis-pedidos/",
            fetch_redirect_response=False,
        )

    def test_lista_solo_los_pedidos_del_usuario(self):
        propio = self.crear_pedido()
        ajeno = self.crear_pedido(usuario=self.otro)
        self.login()

        response = self.client.get("/mis-pedidos/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, propio.payment_ref)
        self.assertNotContains(response, ajeno.payment_ref)
        self.assertEqual(list(response.context["orders"]), [propio])

    def test_orden_descendente_por_fecha(self):
        viejo = self.crear_pedido(cuando=timezone.now() - timedelta(days=2))
        nuevo = self.crear_pedido(cuando=timezone.now())
        self.login()

        response = self.client.get("/mis-pedidos/")

        self.assertEqual(list(response.context["orders"]), [nuevo, viejo])

    def test_detalle_de_pedido_ajeno_devuelve_404(self):
        ajeno = self.crear_pedido(usuario=self.otro)
        self.login()

        response = self.client.get(f"/mis-pedidos/{ajeno.pk}/")

        self.assertEqual(response.status_code, 404)

    def test_detalle_muestra_el_snapshot_aunque_el_producto_fue_borrado(self):
        pedido = self.crear_pedido(cantidad=2)
        self.producto.delete()
        self.login()

        response = self.client.get(f"/mis-pedidos/{pedido.pk}/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Runner Pro")
        self.assertContains(response, "M")
        self.assertContains(response, "89.90")
        self.assertContains(response, "179.80")

    def test_muestra_el_estado_actualizado_tras_el_cambio_del_admin(self):
        pedido = self.crear_pedido()
        self.login()

        self.assertContains(self.client.get(f"/mis-pedidos/{pedido.pk}/"), "Pendiente")

        pedido.status = Order.Status.SHIPPED
        pedido.save()

        detalle = self.client.get(f"/mis-pedidos/{pedido.pk}/")
        historial = self.client.get("/mis-pedidos/")
        self.assertContains(detalle, "Enviado")
        self.assertContains(historial, "Enviado")
