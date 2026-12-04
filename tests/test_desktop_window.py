import tempfile
import time
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock, patch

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
        self.addCleanup(self.destroy_root)
        self.root.withdraw()
        self.root.overrideredirect(True)

    def destroy_root(self):
        for callback in self.root.tk.call("after", "info"):
            self.root.after_cancel(callback)
        self.root.destroy()

    def open_window(self, api):
        from classanalizer.gui.window import DesktopWindow

        window = DesktopWindow(self.root, api)
        self.addCleanup(window.worker.shutdown)
        self.wait_for_window(window)
        return window

    def mock_provider(self, provider):
        return {
            "provider": provider,
            "has_api_key": True,
            "model": "model-a",
            "available_models": [{"id": "model-a"}, {"id": "model-b"}],
            "active_session": None,
        }

    def wait_for_window(self, window):
        deadline = time.monotonic() + 3
        while window.job is not None and time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.01)
        self.assertIsNone(window.job)

    def test_import_displays_artifacts_and_passes_selected_language(self):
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

            window = self.open_window(app.DesktopBridgeApi())
            results_button = window.navigation[window.results_tab][0]
            self.assertTrue(results_button.instate(["disabled"]))
            self.assertTrue(window.analyze_button.instate(["disabled"]))
            self.assertEqual(window.language.get(), "Español")
            self.assertEqual(window.file_info.get(), "Ningún archivo seleccionado")
            window.navigation[window.import_tab][0].invoke()
            window.language.set("English")
            window._update_language()
            self.assertEqual(window.file_info.get(), "No file selected")
            with patch("classanalizer.gui.window.filedialog.askopenfilename", return_value=str(audio)):
                window.file_button.invoke()
            window.navigation[window.record_tab][0].invoke()
            window.navigation[window.import_tab][0].invoke()
            self.assertEqual(window.file_info.get(), "clase.wav")
            window.analyze_button.invoke()
            self.assertTrue(window.analyze_button.instate(["disabled"]))
            self.assertEqual(window.analyze_button.cget("text"), "Analyzing…")
            window.analyze_button.invoke()
            self.wait_for_window(window)

            show_error.assert_not_called()
            self.assertEqual(analyzer.analyze_audio.call_count, 1)
            self.assertEqual(analyzer.analyze_audio.call_args.kwargs["language"], "en")
            self.assertEqual(str(window.results_tab), window.tabs.select())
            self.assertTrue(results_button.instate(["selected", "!disabled"]))
            self.assertEqual(window.markdown.get("1.0", "end-1c"), markdown)
            self.assertEqual(window.summary.get("1.0", "end-1c"), "Resumen de la clase")
            self.assertTrue(Path(window.artifacts["pdf_file"]).is_file())
            self.assertTrue(window.artifact_buttons["tts_audio_file"].instate(["disabled"]))
            with patch.object(window.api, "open_path_in_system", return_value={"status": "success"}) as viewer:
                window.artifact_buttons["pdf_file"].invoke()
                viewer.assert_called_once_with(window.artifacts["pdf_file"])
            window._reset()
            self.assertTrue(results_button.instate(["disabled"]))
            self.assertEqual(str(window.record_tab), window.tabs.select())

    def test_recording_keeps_callbacks_timer_and_error_feedback(self):
        api = Mock(spec=app.DesktopBridgeApi)
        api.get_initial_state.return_value = self.mock_provider("gemini")
        session = {
            "subject": "Redes", "source": "mic", "start_timestamp": time.time() - 10,
            "audio_file": "recording.wav",
        }
        api.start_recording.return_value = api.stop_recording_and_process.return_value = {
            "status": "success", "session": session,
        }
        api.run_analysis.return_value = {"status": "error", "message": "Test error"}
        window = self.open_window(api)
        self.assertEqual(window.timer.get(), "00:00:00")
        self.assertEqual(window.recording_badge.cget("text"), "En espera")
        self.assertEqual([button.cget("value") for button in window.source_buttons], ["meet", "both", "mic"])
        self.assertTrue(window.source_buttons[0].instate(["selected"]))
        self.assertEqual(window.source.get(), "meet")
        window.source_buttons[-1].invoke()
        window.record_subject.set("Redes")
        window.record_button.invoke()
        self.wait_for_window(window)
        api.start_recording.assert_called_once_with("Redes", "mic")
        self.assertEqual(window.record_button.cget("style"), "Danger.TButton")
        self.assertEqual(window.recording_badge.cget("text"), "Grabando")
        self.assertTrue(all(button.instate(["disabled"]) for button in window.source_buttons))
        deadline = time.monotonic() + 2
        while window.timer.get() == "00:00:00" and time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.01)
        self.assertNotEqual(window.timer.get(), "00:00:00")

        with patch("classanalizer.gui.window.messagebox.showerror") as show_error:
            window.record_button.invoke()
            self.wait_for_window(window)
            show_error.assert_called_once()
        api.stop_recording_and_process.assert_called_once_with()
        api.run_analysis.assert_called_once_with("recording.wav", "Redes", "model-a", "gemini", "es")
        self.assertEqual(window.status_tone, "error")
        self.assertEqual(window.recording_badge.cget("text"), "En espera")

    def test_global_validation_requires_confirmation_and_resets_for_new_provider(self):
        api = Mock(spec=app.DesktopBridgeApi)
        api.get_initial_state.return_value = self.mock_provider("gemini")
        api.get_provider_state.return_value = self.mock_provider("anthropic")
        api.validate_api_key.side_effect = [{"is_valid": False}, {"is_valid": True, "models": [
            {"id": "model-a"}, {"id": "model-b"},
        ]}]
        window = self.open_window(api)
        self.assertEqual(window.validation_label.cget("text"), "Sin validar")
        window.model_box.current(1)
        window.validate_button.invoke()
        self.assertEqual(window.validation_label.cget("text"), "Validando…")
        self.wait_for_window(window)
        self.assertEqual(window.validation_label.cget("text"), "Clave no validada")
        window.validate_button.invoke()
        self.wait_for_window(window)
        self.assertEqual(window.validation_label.cget("text"), "Clave válida")
        self.assertEqual(window.model.get(), "model-b")

        self.root.deiconify()
        self.root.update()
        window.provider_box.current(1)
        window.provider_box.event_generate("<<ComboboxSelected>>")
        self.wait_for_window(window)
        api.get_provider_state.assert_called_once_with("anthropic")
        self.assertEqual(window.model.get(), "model-a")
        self.assertEqual(window.validation_label.cget("text"), "Sin validar")

    def test_deepseek_loads_and_validates_in_the_provider_selector(self):
        with (
            patch.object(app, "AI_PROVIDER", "deepseek"),
            patch.object(app, "DEEPSEEK_API_KEY", "local-test-key"),
            patch.object(app, "DEEPSEEK_MODEL", "deepseek-v4-pro"),
            patch.object(app.AudioRecorder, "is_recording", return_value=False),
            patch.object(app.AudioRecorder, "get_session_info", return_value=None),
            patch("classanalizer.deepseek_analyzer.OpenAI") as sdk,
        ):
            sdk.return_value.models.list.return_value.data = [Mock(id="deepseek-v4-pro")]
            window = self.open_window(app.DesktopBridgeApi())
            self.assertEqual(
                tuple(window.provider_box.cget("values")),
                ("Google Gemini", "Anthropic Claude", "OpenAI", "DeepSeek"),
            )
            self.assertEqual(window.provider.get(), "DeepSeek")
            self.assertEqual(window.model.get(), "deepseek-v4-pro")
            window.validate_button.invoke()
            self.wait_for_window(window)
            self.assertEqual(window.validation_label.cget("text"), "Clave válida")

    def test_record_cards_stack_and_keyboard_focus_scrolls_at_minimum_size(self):
        api = Mock(spec=app.DesktopBridgeApi)
        api.get_initial_state.return_value = self.mock_provider("gemini")
        window = self.open_window(api)
        self.root.deiconify()
        self.root.update()
        self.assertEqual(window.recording_card.grid_info()["row"], 0)
        self.assertEqual(window.record_canvas.yview(), (0.0, 1.0))

        self.root.geometry("800x550")
        self.root.update()
        self.assertEqual(window.recording_card.grid_info()["row"], 1)
        self.assertTrue(window.record_scrollbar.winfo_ismapped())
        window.record_button.focus_force()
        self.root.update()
        self.assertGreater(window.record_canvas.yview()[0], 0)
        viewport_bottom = window.record_canvas.winfo_rooty() + window.record_canvas.winfo_height()
        button_bottom = window.record_button.winfo_rooty() + window.record_button.winfo_height()
        self.assertLessEqual(button_bottom, viewport_bottom)
