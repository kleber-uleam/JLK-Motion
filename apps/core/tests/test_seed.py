from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from apps.catalog.models import Category, Product, ProductSize, Size
from apps.orders.models import Order
from apps.orders.services import create_order

User = get_user_model()


class SeedTests(TestCase):
    def sembrar(self, *args):
        call_command("seed", *args, stdout=StringIO())

    def test_seed_crea_catalogo_y_usuarios_de_demo(self):
        self.sembrar()

        self.assertEqual(Product.objects.count(), 12)
        self.assertEqual(Category.objects.count(), 3)
        self.assertEqual(Size.objects.count(), 4)
        self.assertEqual(ProductSize.objects.count(), 48)
        self.assertTrue(
            User.objects.get(username="demo").check_password("Demo12345!")
        )
        admin = User.objects.get(username="admin")
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.check_password("Admin12345!"))

    def test_seed_deja_tallas_agotadas_para_la_demo(self):
        self.sembrar()

        self.assertEqual(ProductSize.objects.filter(stock=0).count(), 5)
        self.assertEqual(
            sum(1 for producto in Product.objects.all() if producto.is_sold_out), 1
        )

    def test_seed_usa_categoria_ropa(self):
        self.sembrar()

        self.assertTrue(Category.objects.filter(name="Ropa", slug="ropa").exists())
        self.assertFalse(Category.objects.filter(slug="indumentaria").exists())

    def test_seed_tiene_productos_para_la_busqueda_run(self):
        self.sembrar()

        self.assertTrue(Product.objects.filter(name__icontains="run").exists())

    def test_if_empty_siembra_cuando_el_catalogo_esta_vacio(self):
        self.sembrar("--if-empty")

        self.assertEqual(Product.objects.count(), 12)

    def test_if_empty_no_toca_un_catalogo_con_datos(self):
        self.sembrar("--if-empty")
        Product.objects.create(
            name="Extra",
            slug="extra",
            price=Decimal("10.00"),
            category=Category.objects.get(slug="ropa"),
        )

        self.sembrar("--if-empty")

        self.assertEqual(Product.objects.count(), 13)
        self.assertTrue(Product.objects.filter(slug="extra").exists())

    def test_seed_reset_es_idempotente(self):
        self.sembrar()
        self.sembrar()
        self.assertEqual(Product.objects.count(), 12)

        self.sembrar("--reset")

        self.assertEqual(Product.objects.count(), 12)

    def test_reset_borra_todos_los_pedidos(self):
        self.sembrar()
        variante = ProductSize.objects.filter(stock__gt=0).first()
        otro = User.objects.create_user(username="comprador", password="Clave12345!")
        create_order(
            user=otro,
            cart={variante.pk: 1},
            data={
                "full_name": "Comprador",
                "phone": "0988888888",
                "address": "Av. Siempre Viva 456",
            },
        )
        self.assertEqual(Order.objects.count(), 1)

        self.sembrar("--reset")

        self.assertEqual(Order.objects.count(), 0)
        self.assertTrue(User.objects.filter(username="comprador").exists())
        self.assertEqual(Product.objects.count(), 12)
        self.assertEqual(ProductSize.objects.filter(stock=0).count(), 5)

    def test_precios_de_demo_en_dolares(self):
        self.sembrar()

        self.assertEqual(
            Product.objects.get(price=Decimal("149.90")).display_price,
            Decimal("149.90"),
        )
        self.assertEqual(
            Product.objects.get(price=Decimal("69.90")).display_price,
            Decimal("59.90"),
        )
        self.assertEqual(Product.objects.filter(promo_price__isnull=False).count(), 1)
