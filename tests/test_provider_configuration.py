import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from google.genai.errors import ServerError

from classanalizer.gui import app


class ProviderConfigurationTests(unittest.TestCase):
    def test_gui_loads_openai_provider_and_lists_only_supported_models(self):
        with (
            patch.object(app, "AI_PROVIDER", "openai"),
            patch.object(app, "OPENAI_API_KEY", "local-test-key"),
            patch.object(app, "OPENAI_MODEL", "gpt-6.2-sol"),
            patch("classanalizer.openai_analyzer.OpenAI") as sdk,
        ):
            sdk.return_value.models.list.return_value = [
                SimpleNamespace(id="gpt-6.2-sol"),
                SimpleNamespace(id="gpt-6-luna"),
                SimpleNamespace(id="gpt-audio"),
            ]
            state = app.DesktopBridgeApi().get_initial_state()

        self.assertEqual(state["provider"], "openai")
        self.assertEqual(state["model"], "gpt-6.2-sol")
        self.assertTrue(state["has_api_key"])
        self.assertNotIn("local-test-key", str(state))
        self.assertEqual(
            [model["id"] for model in state["available_models"]],
            ["gpt-6-luna", "gpt-6.2-sol"],
        )
        self.assertEqual(sdk.call_args.kwargs["api_key"], "local-test-key")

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

    def test_gui_retries_hydrogen_without_switching_models(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(app, "GEMINI_API_KEY", "local-test-key"),
            patch("classanalizer.analyzer.genai.Client") as sdk,
            patch("classanalizer.analyzer.time.sleep"),
        ):
            root = Path(directory)
            audio = root / "clase.wav"
            with wave.open(str(audio), "wb") as wav:
                wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                wav.writeframes(b"\x00\x00" * 16000)

            client = sdk.return_value
            client.files.upload.return_value = SimpleNamespace(
                name="files/test-audio", state=SimpleNamespace(name="ACTIVE")
            )
            generate = client.models.generate_content
            generate.side_effect = ServerError(503, {"status": "UNAVAILABLE"})

            with patch.object(app, "OUTPUT_DIR", root):
                result = app.DesktopBridgeApi().run_analysis(
                    str(audio), "Redes", "gemini-3.6-flash", "gemini", "es"
                )

            self.assertEqual(result["status"], "error", result)
            self.assertIn("503", result["message"])
            self.assertTrue(audio.is_file())
            self.assertEqual(
                [call.kwargs["model"] for call in generate.call_args_list],
                ["gemini-4-hydrogen"] * 3,
            )

    def test_gui_analyzes_wav_with_openai_without_a_key_argument(self):
        transcript = "La clase de redes explica el modelo OSI y la capa de transporte."
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(app, "AI_PROVIDER", "openai"),
            patch.object(app, "OPENAI_API_KEY", "local-test-key"),
            patch.object(app.Exporter, "export_pdf"),
            patch.object(app.Exporter, "export_tts_audio"),
            patch("classanalizer.openai_analyzer.OpenAI") as sdk,
            patch("classanalizer.openai_analyzer.Transcriber") as transcriber,
        ):
            root = Path(directory)
            audio = root / "clase.wav"
            with wave.open(str(audio), "wb") as wav:
                wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                wav.writeframes(b"\x00\x00" * 16000)

            transcriber.return_value.transcribe.return_value = transcript
            create_response = sdk.return_value.responses.create
            create_response.return_value = SimpleNamespace(
                status="completed",
                output_text=(
                    "# Guía de redes\n\n"
                    "## 🎙️ RESUMEN_TTS_INICIO\nResumen de OSI.\n"
                    "## 🎙️ RESUMEN_TTS_FIN"
                ),
            )

            with patch.object(app, "OUTPUT_DIR", root):
                result = app.DesktopBridgeApi().run_analysis(
                    str(audio), "Redes", "gpt-6.2-sol", "openai", "es"
                )

            self.assertEqual(result["status"], "success", result)
            artifacts = result["artifacts"]
            self.assertEqual(artifacts["tts_text"], "Resumen de OSI.")
            self.assertEqual(Path(artifacts["markdown_file"]).read_text().strip(), "# Guía de redes")

        transcriber.return_value.transcribe.assert_called_once_with(audio, language="es")
        create_response.assert_called_once()
        self.assertEqual(create_response.call_args.kwargs["model"], "gpt-6.2-sol")
        self.assertIn(transcript, create_response.call_args.kwargs["input"])
        self.assertFalse(create_response.call_args.kwargs["store"])
