from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.catalog.models import Category, Product, ProductSize, Size


class ProductModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Calzado", slug="calzado")
        self.size_m = Size.objects.create(label="M", order=1)
        self.size_l = Size.objects.create(label="L", order=2)

    def crear_producto(self, **overrides):
        data = {
            "name": "Runner Pro",
            "slug": "runner-pro",
            "description": "Zapatilla de entrenamiento para asfalto.",
            "price": Decimal("129.90"),
            "category": self.category,
        }
        data.update(overrides)
        return Product.objects.create(**data)

    def test_display_price_usa_la_promocion(self):
        producto = self.crear_producto(promo_price=Decimal("79.90"))

        self.assertEqual(producto.display_price, Decimal("79.90"))

    def test_display_price_ignora_promo_mayor_al_precio(self):
        producto = self.crear_producto(promo_price=Decimal("200.00"))

        self.assertEqual(producto.display_price, Decimal("129.90"))

    def test_is_sold_out_sin_variantes(self):
        producto = self.crear_producto()

        self.assertTrue(producto.is_sold_out)

    def test_is_sold_out_cuando_todas_las_tallas_tienen_stock_cero(self):
        producto = self.crear_producto()
        ProductSize.objects.create(product=producto, size=self.size_m, stock=0)
        ProductSize.objects.create(product=producto, size=self.size_l, stock=0)

        self.assertTrue(producto.is_sold_out)

    def test_is_sold_out_es_falso_con_stock_disponible(self):
        producto = self.crear_producto()
        ProductSize.objects.create(product=producto, size=self.size_m, stock=0)
        ProductSize.objects.create(product=producto, size=self.size_l, stock=3)

        self.assertFalse(producto.is_sold_out)


class ProductSizeModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Calzado", slug="calzado")
        self.size = Size.objects.create(label="M", order=1)
        self.producto = Product.objects.create(
            name="Runner Pro",
            slug="runner-pro",
            description="Zapatilla de entrenamiento para asfalto.",
            price=Decimal("129.90"),
            category=self.category,
        )

    def test_available_es_verdadero_con_stock(self):
        variante = ProductSize.objects.create(
            product=self.producto, size=self.size, stock=2
        )

        self.assertTrue(variante.available)

    def test_no_permite_dos_variantes_de_la_misma_talla(self):
        ProductSize.objects.create(product=self.producto, size=self.size, stock=5)

        with self.assertRaises(IntegrityError), transaction.atomic():
            ProductSize.objects.create(product=self.producto, size=self.size, stock=3)
