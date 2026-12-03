from decimal import Decimal

from django.test import RequestFactory, TestCase

from apps.cart import services
from apps.catalog.models import Category, Product, ProductSize, Size


class CartServiceTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.categoria = Category.objects.create(name="Calzado", slug="calzado")
        self.talla = Size.objects.create(label="M", order=1)
        self.producto = Product.objects.create(
            name="Runner Pro",
            slug="runner-pro",
            description="Zapatilla de entrenamiento.",
            price=Decimal("89.90"),
            category=self.categoria,
        )
        self.variante = ProductSize.objects.create(
            product=self.producto, size=self.talla, stock=4
        )

    def request(self):
        request = self.factory.get("/carrito/")
        request.session = self.client.session
        return request

    def test_agregar_dos_veces_suma_la_cantidad(self):
        request = self.request()

        services.add_item(request, self.variante.pk, 1)
        services.add_item(request, self.variante.pk, 2)

        self.assertEqual(services.get_cart(request), {self.variante.pk: 3})

    def test_no_permite_superar_el_stock_disponible(self):
        request = self.request()
        services.add_item(request, self.variante.pk, 3)

        with self.assertRaises(services.CartError):
            services.add_item(request, self.variante.pk, 2)

        self.assertEqual(services.get_cart(request), {self.variante.pk: 3})

    def test_rechaza_cantidad_cero_o_negativa(self):
        request = self.request()

        with self.assertRaises(services.CartError):
            services.add_item(request, self.variante.pk, 0)
        with self.assertRaises(services.CartError):
            services.add_item(request, self.variante.pk, -1)

        self.assertEqual(services.get_cart(request), {})

    def test_rechaza_variante_inexistente(self):
        request = self.request()

        with self.assertRaises(services.CartError):
            services.add_item(request, 9999, 1)

        self.assertEqual(services.get_cart(request), {})

    def test_producto_inactivo_marca_la_linea_no_disponible(self):
        request = self.request()
        services.add_item(request, self.variante.pk, 1)
        self.producto.is_active = False
        self.producto.save()

        resumen = services.get_cart_summary(request)

        self.assertTrue(resumen.has_problems)
        self.assertEqual(len(resumen.lines), 1)
        self.assertIsNotNone(resumen.lines[0].problem)

    def test_total_usa_el_precio_vigente(self):
        request = self.request()
        services.add_item(request, self.variante.pk, 2)

        self.assertEqual(services.get_cart_summary(request).total, Decimal("179.80"))

        self.producto.price = Decimal("99.90")
        self.producto.save()

        self.assertEqual(services.get_cart_summary(request).total, Decimal("199.80"))

    def test_variante_borrada_se_marca_no_disponible_sin_romper(self):
        request = self.request()
        services.add_item(request, self.variante.pk, 1)
        self.variante.delete()

        resumen = services.get_cart_summary(request)

        self.assertTrue(resumen.has_problems)
        self.assertEqual(len(resumen.lines), 1)
        self.assertIsNone(resumen.lines[0].product)
        self.assertIsNotNone(resumen.lines[0].problem)
