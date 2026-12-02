import unittest
from unittest.mock import patch

from classanalizer.gui import app


class ProviderConfigurationTests(unittest.TestCase):
    def test_gui_shows_hydrogen_and_skips_validation_without_a_key(self):
        with (
            patch.object(app, "GEMINI_API_KEY", ""),
            patch.object(app, "validate_provider_key") as validate,
        ):
            bridge = app.DesktopBridgeApi()
            state = bridge.get_provider_state("gemini")
            self.assertEqual(bridge.validate_api_key("gemini"), {"is_valid": False})

        self.assertFalse(state["has_api_key"])
        self.assertEqual(state["model"], "gemini-4-hydrogen")
        self.assertEqual([model["id"] for model in state["available_models"]], ["gemini-4-hydrogen"])
        validate.assert_not_called()

        with (
            patch.object(app, "GEMINI_API_KEY", "local-test-key"),
            patch.object(app, "validate_provider_key", return_value=(True, "")),
        ):
            self.assertEqual(bridge.get_provider_state("gemini")["available_models"], state["available_models"])
            self.assertEqual(bridge.validate_api_key("gemini")["models"], state["available_models"])
