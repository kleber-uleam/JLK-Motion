import os
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.env import env_bool, env_list, require_database, required_env


class EnvHelpersTests(SimpleTestCase):
    def test_env_bool_usa_el_default_si_no_hay_variable(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertTrue(env_bool("DEBUG", default=True))
            self.assertFalse(env_bool("DEBUG", default=False))

    def test_env_bool_entiende_los_valores_de_render(self):
        for crudo, esperado in [("false", False), ("0", False), ("true", True), ("1", True)]:
            with self.subTest(crudo=crudo), patch.dict(os.environ, {"DEBUG": crudo}):
                self.assertIs(env_bool("DEBUG", default=True), esperado)

    def test_env_list_separa_por_coma_y_limpia_espacios(self):
        with patch.dict(os.environ, {"ALLOWED_HOSTS": "a.com, b.com ,"}):
            self.assertEqual(env_list("ALLOWED_HOSTS"), ["a.com", "b.com"])

    def test_env_list_usa_el_default_si_la_variable_esta_vacia(self):
        with patch.dict(os.environ, {"ALLOWED_HOSTS": ""}):
            self.assertEqual(env_list("ALLOWED_HOSTS", ["localhost"]), ["localhost"])

    def test_required_env_falla_con_mensaje_claro(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ImproperlyConfigured) as error:
                required_env("SECRET_KEY")
        self.assertIn("SECRET_KEY", str(error.exception))

    def test_required_env_devuelve_el_valor(self):
        with patch.dict(os.environ, {"SECRET_KEY": "clave"}):
            self.assertEqual(required_env("SECRET_KEY"), "clave")


class RequireDatabaseTests(SimpleTestCase):
    def test_debug_permite_arrancar_sin_base(self):
        self.assertEqual(require_database("", debug=True), "")

    def test_produccion_falla_sin_base(self):
        with self.assertRaises(ImproperlyConfigured) as error:
            require_database("  ", debug=False)
        self.assertIn("DATABASE_URL", str(error.exception))

    def test_devuelve_la_cadena_sin_espacios(self):
        self.assertEqual(
            require_database(" postgres://x ", debug=False), "postgres://x"
        )
