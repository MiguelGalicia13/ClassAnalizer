import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from classanalizer.exporter import Exporter
from classanalizer.gui import app


class TtsExportTests(unittest.TestCase):
    def test_failed_synthesis_preserves_existing_audio(self):
        async def save(path):
            Path(path).write_bytes(b"partial")
            raise ConnectionError("Voice service unavailable")

        with (
            tempfile.TemporaryDirectory() as directory,
            patch("classanalizer.exporter.edge_tts.Communicate") as communicate,
        ):
            audio = Path(directory) / "resumen_audio.mp3"
            audio.write_bytes(b"existing audio")
            communicate.return_value.save.side_effect = save

            with self.assertLogs("classanalizer.exporter", level="WARNING"):
                self.assertIsNone(Exporter.export_tts_audio("Resumen", audio))

            self.assertEqual(audio.read_bytes(), b"existing audio")
            self.assertEqual(list(audio.parent.iterdir()), [audio])

    def test_gui_returns_the_guide_when_voice_service_fails(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(app, "OUTPUT_DIR", Path(directory)),
            patch.object(app, "create_analyzer") as analyzer,
            patch.object(app.Exporter, "export_pdf") as export_pdf,
            patch("classanalizer.exporter.edge_tts.Communicate") as communicate,
        ):
            audio = Path(directory) / "clase.wav"
            with wave.open(str(audio), "wb") as wav:
                wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                wav.writeframes(b"\x00\x00" * 16000)
            analyzer.return_value.analyze_audio.return_value = "# Guía de prueba", "Resumen"
            communicate.return_value.save.side_effect = ConnectionError("Voice service unavailable")

            with self.assertLogs("classanalizer.exporter", level="WARNING"):
                result = app.DesktopBridgeApi().run_analysis(str(audio), "Clase", provider="gemini")

            self.assertEqual(result["status"], "success", result)
            artifacts = result["artifacts"]
            self.assertEqual(Path(artifacts["markdown_file"]).read_text(), "# Guía de prueba")
            self.assertEqual(artifacts["tts_text"], "Resumen")
            self.assertIsNone(artifacts["tts_audio_file"])
            self.assertFalse((Path(artifacts["output_dir"]) / "resumen_audio.mp3").exists())
            export_pdf.assert_called_once()
