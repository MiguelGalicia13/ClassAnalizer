import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from classanalizer.analyzer_factory import (
    create_analyzer,
    fallback_models_for_provider,
    normalize_provider,
)
from classanalizer.deepseek_analyzer import DeepSeekAnalyzer


class DeepSeekAnalyzerTests(unittest.TestCase):
    def test_init_without_key_raises(self):
        with patch("classanalizer.deepseek_analyzer.DEEPSEEK_API_KEY", ""):
            with self.assertRaisesRegex(ValueError, "DEEPSEEK_API_KEY"):
                DeepSeekAnalyzer()

    def test_validate_api_key_success_and_failure(self):
        analyzer = object.__new__(DeepSeekAnalyzer)
        analyzer.client = SimpleNamespace(models=SimpleNamespace(list=Mock()))

        analyzer.client.models.list.return_value = SimpleNamespace(data=[])
        self.assertTrue(analyzer.validate_api_key())

        analyzer.client.models.list.side_effect = RuntimeError("invalid key")
        self.assertFalse(analyzer.validate_api_key())

    def test_list_available_models(self):
        analyzer = object.__new__(DeepSeekAnalyzer)
        analyzer.client = SimpleNamespace(
            models=SimpleNamespace(
                list=Mock(
                    return_value=SimpleNamespace(
                        data=[
                            SimpleNamespace(id="deepseek-v4-flash"),
                            SimpleNamespace(id="custom-model"),
                        ]
                    )
                )
            )
        )

        self.assertEqual(
            analyzer.list_available_models(),
            [
                {
                    "id": "deepseek-v4-flash",
                    "name": "DeepSeek V4 Flash (Recomendado)",
                },
                {"id": "custom-model", "name": "custom-model"},
            ],
        )

    def test_get_balance(self):
        analyzer = object.__new__(DeepSeekAnalyzer)
        analyzer.api_key = "test-key"
        response_body = {
            "is_available": True,
            "balance_infos": [
                {"currency": "USD", "total_balance": "10.00"}
            ],
        }

        with patch(
            "classanalizer.deepseek_analyzer.urlopen",
            return_value=io.BytesIO(json.dumps(response_body).encode()),
        ) as mocked_urlopen:
            self.assertEqual(analyzer.get_balance(), response_body)

        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, analyzer.BALANCE_ENDPOINT)
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")

    def test_analyze_audio_pipeline(self):
        response_text = (
            "# Guía de Estudio\n\n"
            "Contenido de prueba.\n\n"
            "## 🎙️ RESUMEN_TTS_INICIO\nResumen para audio.\n"
            "## 🎙️ RESUMEN_TTS_FIN"
        )
        fake_response = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=response_text)
                )
            ]
        )
        fake_client = SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(
                    create=Mock(return_value=fake_response)
                )
            )
        )

        with patch(
            "classanalizer.deepseek_analyzer.OpenAI",
            return_value=fake_client,
        ), patch("classanalizer.deepseek_analyzer.Transcriber") as transcriber_cls:
            transcriber_cls.return_value.transcribe.return_value = (
                "Esta es una transcripción suficientemente larga para validar el pipeline de análisis."
            )
            analyzer = DeepSeekAnalyzer(
                api_key="test-key",
                model="deepseek-v4-flash",
            )

            with tempfile.TemporaryDirectory() as temp_dir:
                audio_path = Path(temp_dir) / "clase.wav"
                audio_path.touch()
                markdown, tts = analyzer.analyze_audio(
                    audio_path,
                    subject="Redes",
                    date_str="2026-09-01",
                    language="es",
                )

        self.assertEqual(markdown, "# Guía de Estudio\n\nContenido de prueba.")
        self.assertEqual(tts, "Resumen para audio.")
        transcriber_cls.return_value.transcribe.assert_called_once_with(
            audio_path,
            language="es",
        )
        request = fake_client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["model"], "deepseek-v4-flash")
        self.assertEqual(request["reasoning_effort"], "high")
        self.assertEqual(request["extra_body"], {"thinking": {"type": "enabled"}})
        self.assertEqual(request["messages"][0]["role"], "system")


class AnalyzerFactoryDeepSeekTests(unittest.TestCase):
    def test_normalize_provider_and_fallback_models(self):
        self.assertEqual(normalize_provider("deepseek-ai"), "deepseek")
        self.assertEqual(
            [model["id"] for model in fallback_models_for_provider("deepseek")],
            ["deepseek-v4-flash", "deepseek-v4-pro"],
        )

    def test_factory_creates_deepseek_analyzer(self):
        with patch("classanalizer.deepseek_analyzer.OpenAI"), patch(
            "classanalizer.deepseek_analyzer.Transcriber"
        ):
            analyzer = create_analyzer(provider="deepseek", api_key="test-key")

        self.assertIsInstance(analyzer, DeepSeekAnalyzer)
        self.assertEqual(analyzer.provider_name, "DeepSeek")


if __name__ == "__main__":
    unittest.main()
