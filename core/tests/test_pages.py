from django.test import TestCase


class HomeTests(TestCase):
    def test_home_redirige_al_catalogo(self):
        response = self.client.get("/")
        self.assertRedirects(response, "/catalogo/", fetch_redirect_response=False)
