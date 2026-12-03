from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.catalog.models import Category, Product, ProductSize, Size
from apps.orders.models import Order, OrderItem
from apps.orders.services import create_order

User = get_user_model()
PASSWORD = "Clave12345!"


class DashboardProductTests(TestCase):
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
            product=self.producto, size=self.tallas[1], stock=4
        )

    def login(self, usuario):
        self.assertTrue(
            self.client.login(username=usuario.username, password=PASSWORD)
        )

    def datos_producto(self, **overrides):
        datos = {
            "name": "Speed Runner",
            "slug": "speed-runner",
            "description": "Zapatilla de velocidad.",
            "price": "129.90",
            "promo_price": "",
            "category": self.categoria.pk,
            "is_active": "on",
        }
        datos.update(overrides)
        return datos

    def datos_formset(self, filas, iniciales=0, borrar=()):
        datos = {
            "sizes-TOTAL_FORMS": str(len(filas)),
            "sizes-INITIAL_FORMS": str(iniciales),
            "sizes-MIN_NUM_FORMS": "0",
            "sizes-MAX_NUM_FORMS": "1000",
        }
        for indice, (talla, stock, *resto) in enumerate(filas):
            datos[f"sizes-{indice}-size"] = str(talla.pk)
            datos[f"sizes-{indice}-stock"] = str(stock)
            if resto:
                datos[f"sizes-{indice}-id"] = str(resto[0])
            if indice in borrar:
                datos[f"sizes-{indice}-DELETE"] = "on"
        return datos

    def test_anonimo_va_al_login(self):
        response = self.client.get("/panel/")

        self.assertRedirects(
            response,
            "/cuentas/login/?next=/panel/",
            fetch_redirect_response=False,
        )

    def test_cliente_autenticado_recibe_403(self):
        self.login(self.cliente)

        response = self.client.get("/panel/")

        self.assertEqual(response.status_code, 403)

    def test_staff_ve_el_listado_con_inactivos(self):
        inactivo = Product.objects.create(
            name="Trail Viejo",
            slug="trail-viejo",
            price=Decimal("59.90"),
            category=self.categoria,
            is_active=False,
        )
        self.login(self.staff)

        response = self.client.get("/panel/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.producto.name)
        self.assertContains(response, inactivo.name)
        self.assertContains(response, "Inactivo")

    def test_crear_producto_con_tres_tallas(self):
        self.login(self.staff)
        datos = self.datos_producto()
        datos.update(
            self.datos_formset(
                [(talla, 5) for talla in self.tallas]
            )
        )

        response = self.client.post("/panel/productos/nuevo/", datos)

        self.assertRedirects(response, "/panel/", fetch_redirect_response=False)
        creado = Product.objects.get(slug="speed-runner")
        self.assertEqual(
            sorted(creado.sizes.values_list("size__label", "stock")),
            [("L", 5), ("M", 5), ("S", 5)],
        )
        self.assertContains(self.client.get("/catalogo/"), "Speed Runner")

    def test_rechaza_dos_filas_con_la_misma_talla(self):
        self.login(self.staff)
        datos = self.datos_producto()
        datos.update(
            self.datos_formset([(self.tallas[0], 3), (self.tallas[0], 6)])
        )

        response = self.client.post("/panel/productos/nuevo/", datos)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Product.objects.filter(slug="speed-runner").exists())
        self.assertContains(response, "misma talla")

    def test_editar_stock_de_una_talla(self):
        self.login(self.staff)
        datos = self.datos_producto(name="Runner Pro", slug="runner-pro")
        datos.update(
            self.datos_formset(
                [(self.tallas[1], 9, self.variante.pk)], iniciales=1
            )
        )

        response = self.client.post(
            f"/panel/productos/{self.producto.pk}/editar/", datos
        )

        self.assertRedirects(response, "/panel/", fetch_redirect_response=False)
        self.variante.refresh_from_db()
        self.assertEqual(self.variante.stock, 9)

    def test_desactivar_producto_lo_saca_del_catalogo(self):
        self.login(self.staff)
        datos = self.datos_producto(name="Runner Pro", slug="runner-pro")
        datos.pop("is_active")
        datos.update(
            self.datos_formset(
                [(self.tallas[1], 4, self.variante.pk)], iniciales=1
            )
        )

        self.client.post(f"/panel/productos/{self.producto.pk}/editar/", datos)

        self.producto.refresh_from_db()
        self.assertFalse(self.producto.is_active)
        # El aviso flash «Producto «Runner Pro» actualizado.» sigue en la
        # sesión, así que el catálogo se mirá por la ficha del producto.
        self.assertNotContains(
            self.client.get("/catalogo/"), "/catalogo/runner-pro/"
        )
        self.assertContains(self.client.get("/panel/"), "Inactivo")

    def test_eliminar_producto_con_pedidos_no_rompe_el_historial(self):
        pedido = create_order(
            user=self.cliente,
            cart={self.variante.pk: 2},
            data={
                "full_name": "Ana Pérez",
                "phone": "0999999999",
                "address": "Av. Siempre Viva 123",
            },
        )
        self.login(self.staff)

        response = self.client.post(
            f"/panel/productos/{self.producto.pk}/eliminar/"
        )

        self.assertRedirects(response, "/panel/", fetch_redirect_response=False)
        self.assertFalse(Product.objects.filter(pk=self.producto.pk).exists())
        linea = OrderItem.objects.get(order=pedido)
        self.assertIsNone(linea.variant)

        self.login(self.cliente)
        detalle = self.client.get(f"/mis-pedidos/{pedido.pk}/")
        self.assertEqual(detalle.status_code, 200)
        self.assertContains(detalle, "Runner Pro")
        self.assertEqual(Order.objects.count(), 1)
