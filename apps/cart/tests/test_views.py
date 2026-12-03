from decimal import Decimal

from django.test import Client, TestCase

from apps.catalog.models import Category, Product, ProductSize, Size


class CartViewTests(TestCase):
    def setUp(self):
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

    def agregar(self, cantidad=1):
        return self.client.post(
            "/carrito/agregar/",
            {"variant_id": self.variante.pk, "quantity": cantidad},
        )

    def test_agregar_por_post_redirige_al_carrito(self):
        response = self.agregar(2)

        self.assertRedirects(response, "/carrito/", fetch_redirect_response=False)
        self.assertEqual(self.client.session["cart"], {str(self.variante.pk): 2})

    def test_agregar_sin_csrf_es_rechazado(self):
        cliente = Client(enforce_csrf_checks=True)

        response = cliente.post(
            "/carrito/agregar/",
            {"variant_id": self.variante.pk, "quantity": 1},
        )

        self.assertEqual(response.status_code, 403)
        self.assertNotIn("cart", cliente.session)

    def test_carrito_vacio_muestra_enlace_al_catalogo(self):
        response = self.client.get("/carrito/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "vacío")
        self.assertContains(response, 'href="/catalogo/"')

    def test_actualizar_cantidad_recalcula_el_total(self):
        self.agregar(1)

        response = self.client.post(
            "/carrito/actualizar/",
            {"variant_id": self.variante.pk, "quantity": 3},
        )

        self.assertRedirects(response, "/carrito/", fetch_redirect_response=False)
        self.assertContains(self.client.get("/carrito/"), "$269.70")

    def test_quitar_linea(self):
        self.agregar(2)

        response = self.client.post(
            "/carrito/quitar/", {"variant_id": self.variante.pk}
        )

        self.assertRedirects(response, "/carrito/", fetch_redirect_response=False)
        self.assertEqual(self.client.session["cart"], {})
        self.assertContains(self.client.get("/carrito/"), "vacío")

    def test_contador_en_la_navbar_refleja_las_unidades(self):
        self.agregar(2)

        response = self.client.get("/catalogo/")

        self.assertContains(response, '<span class="cart-badge">2</span>', html=False)
