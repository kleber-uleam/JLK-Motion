import os
from unittest.mock import patch

from django.test import SimpleTestCase

from apps.core.startup import seed_demo


class SeedDemoStartupTests(SimpleTestCase):
    @patch.dict(os.environ, {}, clear=True)
    @patch("apps.core.startup.call_command")
    def test_siembra_cuando_la_variable_no_existe(self, call_command):
        seed_demo()

        call_command.assert_called_once_with("seed", "--if-empty")

    @patch.dict(os.environ, {"SEED_DEMO": "false"})
    @patch("apps.core.startup.call_command")
    def test_se_desactiva_con_seed_demo_false(self, call_command):
        seed_demo()

        call_command.assert_not_called()

    @patch.dict(os.environ, {"SEED_DEMO": "true"})
    @patch("apps.core.startup.call_command", side_effect=RuntimeError("sin base"))
    def test_un_error_de_semilla_no_impide_el_arranque(self, call_command):
        seed_demo()

        call_command.assert_called_once_with("seed", "--if-empty")
