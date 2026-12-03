import tempfile
import time
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from classanalizer.gui import app


class DesktopWindowTests(unittest.TestCase):
    def setUp(self):
        try:
            import tkinter as tk
        except ImportError as error:
            self.skipTest(str(error))
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        self.addCleanup(self.root.destroy)
        self.root.withdraw()

    def wait_for_window(self, window):
        deadline = time.monotonic() + 3
        while window.job is not None and time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.01)
        self.assertIsNone(window.job)

    def test_import_displays_artifacts_and_passes_selected_language(self):
        from classanalizer.gui.window import DesktopWindow

        markdown = "# Guía de prueba"
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(app, "AI_PROVIDER", "gemini"),
            patch.object(app, "GEMINI_API_KEY", ""),
            patch.object(app, "OUTPUT_DIR", Path(directory)),
            patch.object(app.AudioRecorder, "is_recording", return_value=False),
            patch.object(app, "create_analyzer") as create_analyzer,
            patch.object(app.Exporter, "export_tts_audio", return_value=None),
            patch("classanalizer.gui.window.messagebox.showerror") as show_error,
        ):
            audio = Path(directory) / "clase.wav"
            with wave.open(str(audio), "wb") as wav:
                wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                wav.writeframes(b"\x00\x00" * 16000)
            analyzer = create_analyzer.return_value
            analyzer.analyze_audio.return_value = markdown, "Resumen de la clase"

            window = DesktopWindow(self.root, app.DesktopBridgeApi())
            self.addCleanup(window.worker.shutdown)
            self.wait_for_window(window)
            self.assertTrue(window.analyze_button.instate(["disabled"]))
            window.tabs.select(window.import_tab)
            window.language.set("Español")
            window._update_language()
            with patch("classanalizer.gui.window.filedialog.askopenfilename", return_value=str(audio)):
                window.file_button.invoke()
            window.analyze_button.invoke()
            self.assertTrue(window.analyze_button.instate(["disabled"]))
            self.wait_for_window(window)

            show_error.assert_not_called()
            self.assertEqual(analyzer.analyze_audio.call_args.kwargs["language"], "es")
            self.assertEqual(str(window.results_tab), window.tabs.select())
            self.assertEqual(window.markdown.get("1.0", "end-1c"), markdown)
            self.assertTrue(Path(window.artifacts["pdf_file"]).is_file())
            self.assertTrue(window.artifact_buttons["tts_audio_file"].instate(["disabled"]))
