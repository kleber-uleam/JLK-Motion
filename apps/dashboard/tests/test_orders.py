from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.catalog.models import Category, Product, ProductSize, Size
from apps.orders.models import Order
from apps.orders.services import create_order

User = get_user_model()
PASSWORD = "Clave12345!"


class DashboardOrderTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="staff", password=PASSWORD, is_staff=True
        )
        self.cliente = User.objects.create_user(
            username="cliente", password=PASSWORD
        )
        self.categoria = Category.objects.create(name="Calzado", slug="calzado")
        self.tallas = [
            Size.objects.create(label=etiqueta, order=orden)
            for orden, etiqueta in enumerate(["S", "M", "L"], start=1)
        ]
        self.producto = Product.objects.create(
            name="Runner Pro",
            slug="runner-pro",
            description="Zapatilla de competición.",
            price=Decimal("89.90"),
            category=self.categoria,
        )
        self.variante = ProductSize.objects.create(
            product=self.producto, size=self.tallas[1], stock=10
        )
        self.otra_variante = ProductSize.objects.create(
            product=self.producto, size=self.tallas[2], stock=5
        )

    def login(self, usuario):
        self.assertTrue(
            self.client.login(username=usuario.username, password=PASSWORD)
        )

    def crear_pedido(self, carrito=None):
        return create_order(
            user=self.cliente,
            cart=carrito or {self.variante.pk: 2},
            data={
                "full_name": "Ana Pérez",
                "phone": "0999999999",
                "address": "Av. Siempre Viva 123",
            },
        )

    def cambiar_estado(self, pedido, estado):
        return self.client.post(
            f"/panel/pedidos/{pedido.pk}/", {"status": estado}, follow=True
        )

    def test_lista_filtra_por_estado(self):
        pendiente = self.crear_pedido()
        enviado = self.crear_pedido()
        Order.objects.filter(pk=enviado.pk).update(status=Order.Status.SHIPPED)
        self.login(self.staff)

        response = self.client.get("/panel/pedidos/?status=enviado")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, enviado.payment_ref)
        self.assertNotContains(response, pendiente.payment_ref)

    def test_cambiar_a_enviado_se_ve_en_el_historial_del_cliente(self):
        pedido = self.crear_pedido()
        self.login(self.staff)

        response = self.cambiar_estado(pedido, "enviado")

        self.assertRedirects(
            response, f"/panel/pedidos/{pedido.pk}/", fetch_redirect_response=False
        )
        pedido.refresh_from_db()
        self.assertEqual(pedido.status, Order.Status.SHIPPED)

        self.login(self.cliente)
        historial = self.client.get("/mis-pedidos/")
        self.assertContains(historial, pedido.payment_ref)
        self.assertContains(historial, "Enviado")

    def test_cancelar_repone_el_stock_de_la_variante_exacta(self):
        pedido = self.crear_pedido(carrito={self.variante.pk: 3})
        self.login(self.staff)

        self.cambiar_estado(pedido, "cancelado")

        pedido.refresh_from_db()
        self.variante.refresh_from_db()
        self.assertEqual(pedido.status, Order.Status.CANCELLED)
        self.assertEqual(self.variante.stock, 10)

    def test_cancelar_repone_bien_aunque_el_producto_se_renombre(self):
        pedido = self.crear_pedido(carrito={self.variante.pk: 3})
        self.producto.name = "Runner Renombrado"
        self.producto.price = Decimal("199.90")
        self.producto.save()
        self.tallas[1].label = "XXL"
        self.tallas[1].save()
        self.login(self.staff)

        self.cambiar_estado(pedido, "cancelado")

        self.variante.refresh_from_db()
        self.assertEqual(self.variante.stock, 10)
        self.assertEqual(
            ProductSize.objects.get(pk=self.variante.pk).size.label, "XXL"
        )

    def test_cancelar_avisa_si_la_variante_ya_no_existe(self):
        pedido = self.crear_pedido(
            carrito={self.variante.pk: 2, self.otra_variante.pk: 1}
        )
        borrada = self.variante
        borrada.delete()
        self.login(self.staff)

        response = self.cambiar_estado(pedido, "cancelado")

        pedido.refresh_from_db()
        self.otra_variante.refresh_from_db()
        self.assertEqual(pedido.status, Order.Status.CANCELLED)
        self.assertEqual(self.otra_variante.stock, 5)
        self.assertContains(response, "Runner Pro talla M")

    def test_cancelar_dos_veces_no_duplica_el_stock(self):
        pedido = self.crear_pedido(carrito={self.variante.pk: 3})
        self.login(self.staff)

        self.cambiar_estado(pedido, "cancelado")
        self.cambiar_estado(pedido, "cancelado")

        self.variante.refresh_from_db()
        self.assertEqual(self.variante.stock, 10)

    def test_no_se_puede_cancelar_un_pedido_entregado(self):
        pedido = self.crear_pedido(carrito={self.variante.pk: 3})
        Order.objects.filter(pk=pedido.pk).update(status=Order.Status.DELIVERED)
        self.login(self.staff)

        self.cambiar_estado(pedido, "cancelado")

        pedido.refresh_from_db()
        self.variante.refresh_from_db()
        self.assertEqual(pedido.status, Order.Status.DELIVERED)
        self.assertEqual(self.variante.stock, 7)

    def test_no_se_puede_reactivar_un_pedido_cancelado(self):
        pedido = self.crear_pedido(carrito={self.variante.pk: 3})
        Order.objects.filter(pk=pedido.pk).update(status=Order.Status.CANCELLED)
        self.login(self.staff)

        self.cambiar_estado(pedido, "pendiente")

        pedido.refresh_from_db()
        self.assertEqual(pedido.status, Order.Status.CANCELLED)

    def test_cliente_no_puede_cambiar_estados(self):
        pedido = self.crear_pedido()
        self.login(self.cliente)

        response = self.client.post(
            f"/panel/pedidos/{pedido.pk}/", {"status": "enviado"}
        )

        self.assertEqual(response.status_code, 403)
        pedido.refresh_from_db()
        self.assertEqual(pedido.status, Order.Status.PENDING)
