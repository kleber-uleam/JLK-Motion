from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.catalog.models import Category, Product, ProductSize, Size
from apps.orders.models import Order
from apps.orders.services import InsufficientStock, create_order

User = get_user_model()


class CreateOrderTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username="cliente", password="Clave12345!"
        )
        self.categoria = Category.objects.create(name="Calzado", slug="calzado")
        self.talla_m = Size.objects.create(label="M", order=1)
        self.talla_l = Size.objects.create(label="L", order=2)
        self.producto = Product.objects.create(
            name="Runner Pro",
            slug="runner-pro",
            description="Zapatilla de competición.",
            price=Decimal("89.90"),
            category=self.categoria,
        )
        self.variante = ProductSize.objects.create(
            product=self.producto, size=self.talla_m, stock=5
        )
        self.datos = {
            "full_name": "Ana Pérez",
            "phone": "0999999999",
            "address": "Av. Siempre Viva 123",
        }

    def crear_pedido(self, carrito=None, datos=None):
        return create_order(
            user=self.usuario,
            cart=carrito if carrito is not None else {self.variante.pk: 2},
            data=datos if datos is not None else self.datos,
        )

    def test_crea_orden_con_snapshot_de_nombre_talla_y_precio(self):
        pedido = self.crear_pedido()

        item = pedido.items.get()
        self.assertEqual(pedido.user, self.usuario)
        self.assertEqual(pedido.status, Order.Status.PENDING)
        self.assertEqual(pedido.total, Decimal("179.80"))
        self.assertEqual(pedido.full_name, "Ana Pérez")
        self.assertEqual(pedido.phone, "0999999999")
        self.assertEqual(pedido.address, "Av. Siempre Viva 123")
        self.assertEqual(item.product_name, "Runner Pro")
        self.assertEqual(item.size_label, "M")
        self.assertEqual(item.unit_price, Decimal("89.90"))
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.subtotal, Decimal("179.80"))

    def test_genera_referencia_de_pago_con_formato_jlk(self):
        pedido = self.crear_pedido()

        self.assertTrue(pedido.payment_ref.startswith("JLK-"))
        self.assertEqual(len(pedido.payment_ref), 12)

    def test_cada_item_guarda_la_fk_a_su_variante(self):
        otro_producto = Product.objects.create(
            name="Buzo Kinetic",
            slug="buzo-kinetic",
            description="Buzo con capucha.",
            price=Decimal("79.90"),
            category=self.categoria,
        )
        otra_variante = ProductSize.objects.create(
            product=otro_producto, size=self.talla_l, stock=3
        )

        pedido = self.crear_pedido({self.variante.pk: 1, otra_variante.pk: 2})

        self.assertEqual(
            {item.variant_id for item in pedido.items.all()},
            {self.variante.pk, otra_variante.pk},
        )

    def test_descuenta_stock_de_cada_variante(self):
        self.crear_pedido({self.variante.pk: 2})

        self.variante.refresh_from_db()
        self.assertEqual(self.variante.stock, 3)

    def test_el_total_ignora_precios_enviados_por_el_cliente(self):
        datos_manipulados = {
            **self.datos,
            "total": "1.00",
            "unit_price": "1.00",
            "price": "1.00",
        }

        pedido = self.crear_pedido({self.variante.pk: 2}, datos_manipulados)

        self.assertEqual(pedido.total, Decimal("179.80"))
        self.assertEqual(pedido.items.get().unit_price, Decimal("89.90"))

    def test_falla_completo_si_una_variante_no_alcanza(self):
        otra_variante = ProductSize.objects.create(
            product=self.producto, size=self.talla_l, stock=1
        )

        with self.assertRaises(InsufficientStock) as error:
            self.crear_pedido({self.variante.pk: 1, otra_variante.pk: 2})

        self.assertEqual(Order.objects.count(), 0)
        self.variante.refresh_from_db()
        otra_variante.refresh_from_db()
        self.assertEqual(self.variante.stock, 5)
        self.assertEqual(otra_variante.stock, 1)
        self.assertEqual(str(error.exception), "Solo quedan 1 unidades de Runner Pro talla L.")

    def test_falla_si_el_producto_esta_inactivo(self):
        self.producto.is_active = False
        self.producto.save()

        with self.assertRaises(InsufficientStock):
            self.crear_pedido({self.variante.pk: 1})

        self.assertEqual(Order.objects.count(), 0)
        self.variante.refresh_from_db()
        self.assertEqual(self.variante.stock, 5)

    def test_no_deja_stock_negativo(self):
        with self.assertRaises(InsufficientStock) as error:
            self.crear_pedido({self.variante.pk: 9})

        self.variante.refresh_from_db()
        self.assertEqual(self.variante.stock, 5)
        self.assertEqual(error.exception.available, 5)
        self.assertEqual(Order.objects.count(), 0)

    def test_el_pedido_conserva_precio_aunque_cambie_el_producto(self):
        pedido = self.crear_pedido({self.variante.pk: 2})

        self.producto.price = Decimal("129.90")
        self.producto.name = "Runner Pro v2"
        self.producto.save()
        self.talla_m.label = "XG"
        self.talla_m.save()

        item = pedido.items.get()
        self.assertEqual(item.unit_price, Decimal("89.90"))
        self.assertEqual(item.product_name, "Runner Pro")
        self.assertEqual(item.size_label, "M")
        self.assertEqual(pedido.total, Decimal("179.80"))

    def test_borrar_la_variante_conserva_el_pedido(self):
        pedido = self.crear_pedido({self.variante.pk: 1})

        self.variante.delete()

        item = pedido.items.get()
        self.assertIsNone(item.variant)
        self.assertEqual(item.product_name, "Runner Pro")
        self.assertEqual(pedido.total, Decimal("89.90"))
