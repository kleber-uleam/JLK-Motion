from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.catalog.models import Category, Product, ProductSize, Size
from apps.orders.models import Order
from apps.orders.services import InsufficientStock, create_order

User = get_user_model()


class CheckoutTests(TestCase):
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
            product=self.producto, size=self.talla, stock=5
        )

    def datos_validos(self, **overrides):
        datos = {
            "full_name": "Ana Pérez",
            "phone": "0999999999",
            "address": "Av. Siempre Viva 123",
            "card_name": "ANA PEREZ",
            "card_number": "4242424242424242",
            "card_expiry": "12/30",
            "card_cvv": "123",
        }
        datos.update(overrides)
        return datos

    def login(self, usuario=None):
        usuario = usuario or self.usuario
        self.assertTrue(
            self.client.login(username=usuario.username, password="Clave12345!")
        )

    def agregar_al_carrito(self, cantidad=1):
        return self.client.post(
            "/carrito/agregar/",
            {"variant_id": self.variante.pk, "quantity": cantidad},
        )

    def test_requiere_login(self):
        response = self.client.get("/checkout/")

        self.assertRedirects(
            response, "/cuentas/login/?next=/checkout/", fetch_redirect_response=False
        )

    def test_carrito_vacio_redirige_al_carrito_con_aviso(self):
        self.login()

        response = self.client.get("/checkout/", follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.redirect_chain[-1][0], "/carrito/")
        self.assertContains(response, "Tu carrito está vacío")
        self.assertEqual(Order.objects.count(), 0)

    def test_carrito_con_linea_no_disponible_bloquea_el_checkout(self):
        self.login()
        self.agregar_al_carrito(1)
        self.variante.delete()

        response = self.client.get("/checkout/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "no está disponible")
        self.assertNotContains(response, "Confirmar pedido")
        self.assertContains(response, "Volver al carrito")

    def test_vencimiento_sin_barra_se_normaliza(self):
        self.login()
        self.agregar_al_carrito(1)

        response = self.client.post(
            "/checkout/", self.datos_validos(card_expiry="1230")
        )

        pedido = Order.objects.get()
        self.assertRedirects(
            response,
            f"/pedido/{pedido.pk}/confirmado/",
            fetch_redirect_response=False,
        )

    def test_tarjeta_invalida_no_crea_pedido(self):
        self.login()
        self.agregar_al_carrito(2)

        response = self.client.post(
            "/checkout/", self.datos_validos(card_number="12345")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "16 dígitos")
        self.assertEqual(Order.objects.count(), 0)
        self.variante.refresh_from_db()
        self.assertEqual(self.variante.stock, 5)

    def test_pago_valido_crea_pedido_y_vacia_el_carrito(self):
        self.login()
        self.agregar_al_carrito(2)

        response = self.client.post("/checkout/", self.datos_validos())

        pedido = Order.objects.get()
        self.assertRedirects(
            response,
            f"/pedido/{pedido.pk}/confirmado/",
            fetch_redirect_response=False,
        )
        self.assertEqual(pedido.user, self.usuario)
        self.assertEqual(pedido.total, Decimal("179.80"))
        self.assertEqual(pedido.items.get().product_name, "Runner Pro")
        self.assertNotIn("cart", self.client.session)
        self.variante.refresh_from_db()
        self.assertEqual(self.variante.stock, 3)

    @patch(
        "apps.orders.views.create_order",
        side_effect=InsufficientStock("Runner Pro", "M", 1),
    )
    def test_stock_insuficiente_muestra_mensaje_y_conserva_el_carrito(
        self, crear_pedido
    ):
        self.login()
        self.agregar_al_carrito(2)

        response = self.client.post("/checkout/", self.datos_validos())

        self.assertTrue(crear_pedido.called)
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, "Solo quedan 1 unidades de Runner Pro talla M."
        )
        self.assertEqual(self.client.session["cart"], {str(self.variante.pk): 2})
        self.assertEqual(Order.objects.count(), 0)

    def test_segundo_post_seguido_no_crea_pedido_duplicado(self):
        self.login()
        self.agregar_al_carrito(2)

        self.client.post("/checkout/", self.datos_validos())
        segundo = self.client.post("/checkout/", self.datos_validos())

        self.assertEqual(Order.objects.count(), 1)
        self.assertRedirects(
            segundo, "/carrito/", fetch_redirect_response=False
        )
        self.variante.refresh_from_db()
        self.assertEqual(self.variante.stock, 3)

    def test_confirmacion_no_reenvia_el_post_al_recargar(self):
        self.login()
        self.agregar_al_carrito(1)
        self.client.post("/checkout/", self.datos_validos())

        pedido = Order.objects.get()
        response = self.client.get(f"/pedido/{pedido.pk}/confirmado/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, pedido.payment_ref)
        self.assertEqual(Order.objects.count(), 1)

    def test_no_se_puede_ver_la_confirmacion_de_un_pedido_ajeno(self):
        pedido = create_order(
            user=self.otro,
            cart={self.variante.pk: 1},
            data={
                "full_name": "Otra Persona",
                "phone": "0988888888",
                "address": "Calle Falsa 456",
            },
        )
        self.login()

        response = self.client.get(f"/pedido/{pedido.pk}/confirmado/")

        self.assertEqual(response.status_code, 404)
