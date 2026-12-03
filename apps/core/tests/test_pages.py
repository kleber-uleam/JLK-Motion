from decimal import Decimal

from django.test import TestCase

from apps.catalog.models import Category, Product, ProductSize, Size


class LandingTests(TestCase):
    def crear_producto(self, nombre, slug, activo=True, imagen=""):
        categoria, _ = Category.objects.get_or_create(name="Calzado", slug="calzado")
        talla, _ = Size.objects.get_or_create(label="M", defaults={"order": 1})
        producto = Product.objects.create(
            name=nombre,
            slug=slug,
            description="Zapatilla técnica.",
            price=Decimal("89.90"),
            category=categoria,
            is_active=activo,
            image=imagen,
        )
        ProductSize.objects.create(product=producto, size=talla, stock=3)
        return producto

    def test_la_portada_es_la_landing(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/landing.html")
        self.assertContains(response, "Equipo técnico para el asfalto y el trail")
        self.assertContains(response, "Ver catálogo")

    def test_destacados_solo_muestra_productos_activos(self):
        self.crear_producto("Runner Pro", "runner-pro")
        self.crear_producto("Trail Oculto", "trail-oculto", activo=False)

        response = self.client.get("/")

        self.assertContains(response, "Runner Pro")
        self.assertNotContains(response, "Trail Oculto")

    def test_portada_sin_productos_no_falla(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Todavía no hay productos publicados")

    def test_destacados_tolera_una_imagen_inexistente(self):
        self.crear_producto("Buzo Kinetic", "buzo-kinetic", imagen="products/borrada.jpg")

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Buzo Kinetic")
