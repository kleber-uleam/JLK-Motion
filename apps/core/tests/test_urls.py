from django.test import SimpleTestCase
from django.urls import reverse


class UrlContractTests(SimpleTestCase):
    def test_rutas_publicas_no_cambian(self):
        casos = [
            ("core:home", {}, "/"),
            ("core:health", {}, "/salud/"),
            ("catalog:list", {}, "/catalogo/"),
            ("catalog:detail", {"slug": "runner-pro"}, "/catalogo/runner-pro/"),
            ("cart:detail", {}, "/carrito/"),
            ("cart:add", {}, "/carrito/agregar/"),
            ("orders:checkout", {}, "/checkout/"),
            ("orders:history", {}, "/mis-pedidos/"),
            ("accounts:login", {}, "/cuentas/login/"),
            ("dashboard:product_list", {}, "/panel/"),
            ("dashboard:order_detail", {"pk": 3}, "/panel/pedidos/3/"),
        ]
        for nombre, kwargs, ruta in casos:
            with self.subTest(nombre=nombre):
                self.assertEqual(reverse(nombre, kwargs=kwargs), ruta)
