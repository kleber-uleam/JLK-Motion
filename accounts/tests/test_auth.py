from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()

REGISTRO = "/cuentas/registro/"
LOGIN = "/cuentas/login/"
LOGOUT = "/cuentas/logout/"


class AuthTests(TestCase):
    def registrar(self, **overrides):
        datos = {
            "username": "nuevo",
            "email": "nuevo@example.com",
            "password1": "ClaveSegura2026!",
            "password2": "ClaveSegura2026!",
        }
        datos.update(overrides)
        return self.client.post(REGISTRO, datos)

    def test_registro_crea_usuario_y_loguea(self):
        response = self.registrar()

        self.assertRedirects(response, "/", fetch_redirect_response=False)
        usuario = User.objects.get(username="nuevo")
        self.assertEqual(usuario.email, "nuevo@example.com")
        self.assertEqual(int(self.client.session["_auth_user_id"]), usuario.pk)

    def test_registro_duplicado_muestra_error_de_usuario(self):
        self.registrar()

        response = self.registrar(email="otro@example.com")

        self.assertEqual(response.status_code, 200)
        self.assertIn("username", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 1)

    def test_registro_email_duplicado_muestra_error(self):
        self.registrar()

        response = self.registrar(username="otro")

        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 1)

    def test_registro_exige_email(self):
        response = self.registrar(email="")

        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
        self.assertFalse(User.objects.exists())

    def test_login_respeta_el_parametro_next(self):
        User.objects.create_user(username="cliente", password="ClaveSegura2026!")

        response = self.client.post(
            f"{LOGIN}?next=/catalogo/",
            {"username": "cliente", "password": "ClaveSegura2026!"},
        )

        self.assertRedirects(response, "/catalogo/", fetch_redirect_response=False)

    def test_logout_solo_por_post(self):
        User.objects.create_user(username="cliente", password="ClaveSegura2026!")
        self.client.login(username="cliente", password="ClaveSegura2026!")

        response = self.client.get(LOGOUT)

        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_por_post_cierra_la_sesion(self):
        User.objects.create_user(username="cliente", password="ClaveSegura2026!")
        self.client.login(username="cliente", password="ClaveSegura2026!")

        response = self.client.post(LOGOUT)

        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)
