from decimal import Decimal

from django.templatetags.static import static
from django.test import TestCase

from apps.catalog.models import Category, Product, ProductSize, Size


class CatalogViewTests(TestCase):
    def setUp(self):
        self.calzado = Category.objects.create(name="Calzado", slug="calzado")
        self.ropa = Category.objects.create(name="Ropa", slug="ropa")
        self.talla_m = Size.objects.create(label="M", order=1)
        self.talla_l = Size.objects.create(label="L", order=2)

    def crear(self, nombre, slug, precio, categoria=None, descripcion="", activo=True):
        producto = Product.objects.create(
            name=nombre,
            slug=slug,
            description=descripcion,
            price=Decimal(precio),
            category=categoria or self.calzado,
            is_active=activo,
        )
        ProductSize.objects.create(product=producto, size=self.talla_m, stock=3)
        ProductSize.objects.create(product=producto, size=self.talla_l, stock=0)
        return producto

    def test_solo_lista_productos_activos(self):
        self.crear("Runner Activo", "runner-activo", "99.90")
        self.crear("Runner Oculto", "runner-oculto", "89.90", activo=False)

        response = self.client.get("/catalogo/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Runner Activo")
        self.assertNotContains(response, "Runner Oculto")

    def test_filtra_por_texto_en_nombre_o_descripcion(self):
        self.crear("Runner Pro", "runner-pro", "129.90")
        self.crear(
            "Zapatilla Trail",
            "zapatilla-trail",
            "109.90",
            descripcion="Calzado para trail running en montaña.",
        )
        self.crear("Buzo Kinetic", "buzo-kinetic", "79.90")

        response = self.client.get("/catalogo/", {"q": "run"})

        self.assertContains(response, "Runner Pro")
        self.assertContains(response, "Zapatilla Trail")
        self.assertNotContains(response, "Buzo Kinetic")

    def test_filtra_por_categoria(self):
        self.crear("Runner Pro", "runner-pro", "129.90", categoria=self.calzado)
        self.crear("Buzo Kinetic", "buzo-kinetic", "79.90", categoria=self.ropa)

        response = self.client.get("/catalogo/", {"category": "calzado"})

        self.assertContains(response, "Runner Pro")
        self.assertNotContains(response, "Buzo Kinetic")

    def test_filtra_por_rango_de_precio_inclusivo(self):
        self.crear("Por Debajo", "por-debajo", "49.90")
        self.crear("En El Limite Bajo", "en-el-limite-bajo", "50.00")
        self.crear("En El Limite Alto", "en-el-limite-alto", "100.00")
        self.crear("Por Encima", "por-encima", "100.01")

        response = self.client.get("/catalogo/", {"min": "50", "max": "100"})

        self.assertContains(response, "En El Limite Bajo")
        self.assertContains(response, "En El Limite Alto")
        self.assertNotContains(response, "Por Debajo")
        self.assertNotContains(response, "Por Encima")

    def test_filtros_combinados(self):
        self.crear("Runner Pro", "runner-pro", "129.90", categoria=self.calzado)
        self.crear("Runner Buzo", "runner-buzo", "79.90", categoria=self.ropa)
        self.crear(
            "Trail Attack",
            "trail-attack",
            "250.00",
            categoria=self.calzado,
            descripcion="Para trail running.",
        )

        response = self.client.get(
            "/catalogo/", {"q": "run", "category": "calzado", "max": "200"}
        )

        self.assertContains(response, "Runner Pro")
        self.assertNotContains(response, "Runner Buzo")
        self.assertNotContains(response, "Trail Attack")
        self.assertEqual(len(response.context["page_obj"].object_list), 1)

    def test_pagina_de_12_productos_tiene_9_en_la_primera(self):
        for numero in range(12):
            self.crear(f"Producto {numero:02d}", f"producto-{numero}", "99.90")

        primera = self.client.get("/catalogo/")
        segunda = self.client.get("/catalogo/", {"page": 2})

        self.assertEqual(len(primera.context["page_obj"].object_list), 9)
        self.assertTrue(primera.context["page_obj"].has_next())
        self.assertEqual(len(segunda.context["page_obj"].object_list), 3)
        self.assertFalse(segunda.context["page_obj"].has_next())

    def test_detalle_muestra_talla_agotada_deshabilitada(self):
        producto = self.crear("Runner Pro", "runner-pro", "129.90")
        disponible = producto.sizes.get(size=self.talla_m)
        agotada = producto.sizes.get(size=self.talla_l)

        response = self.client.get("/catalogo/runner-pro/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'value="{disponible.pk}"')
        self.assertContains(response, f'value="{agotada.pk}" disabled')

    def test_producto_sin_imagen_usa_el_respaldo_de_su_categoria(self):
        self.crear("Buzo Kinetic", "buzo-kinetic", "79.90", categoria=self.ropa)

        producto = Product.objects.get(slug="buzo-kinetic")
        response = self.client.get("/catalogo/buzo-kinetic/")

        self.assertEqual(producto.fallback_image, "img/fallback/ropa.jpg")
        self.assertContains(response, static("img/fallback/ropa.jpg"))
        self.assertNotContains(response, "placeholder.svg")

    def test_producto_sin_stock_muestra_agotado(self):
        producto = self.crear("Chaqueta Wind", "chaqueta-wind", "119.90")
        producto.sizes.update(stock=0)

        response = self.client.get("/catalogo/chaqueta-wind/")

        self.assertContains(response, "Agotado")

    def test_precio_se_muestra_con_punto_decimal(self):
        self.crear("Runner Pro", "runner-pro", "129.90")

        listado = self.client.get("/catalogo/")
        detalle = self.client.get("/catalogo/runner-pro/")

        self.assertContains(listado, "$129.90")
        self.assertContains(detalle, "$129.90")
