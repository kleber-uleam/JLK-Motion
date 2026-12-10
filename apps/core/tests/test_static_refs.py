import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase

from apps.core.static_checks import missing_static_refs, static_refs, template_dirs


class StaticRefsTests(SimpleTestCase):
    def test_encuentra_estaticos_literales_con_una_o_dos_comillas(self):
        fuente = (
            "{% load static %}\n"
            "<link href=\"{% static 'css/jlk.css' %}\">\n"
            "<script src='{% static \"js/jlk.js\" %}'></script>\n"
        )

        self.assertEqual(static_refs(fuente), ["css/jlk.css", "js/jlk.js"])

    def test_ignora_los_estaticos_dinamicos(self):
        self.assertEqual(static_refs("{% static product.fallback_image %}"), [])

    def test_solo_reporta_las_referencias_que_no_existen(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "ok.html").write_text(
                "{% static 'css/jlk.css' %}", encoding="utf-8"
            )
            Path(tmp, "roto.html").write_text(
                "{% static 'css/no-existe.css' %}", encoding="utf-8"
            )

            missing = missing_static_refs(
                [tmp], find=lambda name: name == "css/jlk.css"
            )

        self.assertEqual(
            [(path.name, name) for path, name in missing], [("roto.html", "css/no-existe.css")]
        )

    def test_las_plantillas_del_proyecto_referencian_estaticos_existentes(self):
        self.assertEqual(missing_static_refs(template_dirs()), [])

    def test_el_comando_falla_con_un_estatico_inexistente(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "roto.html").write_text(
                "{% static 'img/no-existe.jpg' %}", encoding="utf-8"
            )

            with patch(
                "apps.core.management.commands.check_static_refs.template_dirs",
                return_value=[Path(tmp)],
            ):
                with self.assertRaises(CommandError) as error:
                    call_command("check_static_refs")

        self.assertIn("img/no-existe.jpg", str(error.exception))
