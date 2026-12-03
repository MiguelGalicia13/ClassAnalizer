import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Optional
from google import genai
from google.genai import types

from classanalizer.analyzer_factory import fallback_models_for_provider
from classanalizer.base_analyzer import BaseAnalyzer, split_analysis
from classanalizer.config import GEMINI_API_KEY, GEMINI_HYDROGEN_MODEL, GEMINI_MODEL
from classanalizer.platform_utils import get_ffmpeg_binary
from classanalizer.prompts import get_prompts


class GeminiAnalyzer(BaseAnalyzer):
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or GEMINI_API_KEY
        if not self.api_key:
            raise ValueError(
                "No se encontró GEMINI_API_KEY. Configúrala en el archivo .env o en tus variables de entorno.\n"
                "Puedes obtener tu clave gratuita en: https://aistudio.google.com/app/apikey"
            )
        self.default_model = model or GEMINI_MODEL
        self.client = genai.Client(api_key=self.api_key)

    @property
    def provider_name(self) -> str:
        return "Google Gemini"

    def validate_api_key(self) -> bool:
        """Valida la clave listando modelos sin ejecutar una inferencia."""
        try:
            next(iter(self.client.models.list()), None)
            return True
        except Exception:
            return False

    def list_available_models(self) -> list[dict[str, Any]]:
        """Devuelve los modelos Gemini que la interfaz puede seleccionar."""
        return fallback_models_for_provider("gemini")

    @staticmethod
    def _extract_audio_if_video(file_path: Path) -> tuple[Path, bool]:
        """Si el archivo es un video (.mp4, .mkv, etc.), extrae solo el audio MP3 para optimizar tamaño."""
        video_extensions = {".mp4", ".mkv", ".mov", ".avi", ".webm"}
        if file_path.suffix.lower() in video_extensions:
            temp_audio = Path(tempfile.gettempdir()) / f"extracted_{file_path.stem}_{int(time.time())}.mp3"
            cmd = [
                get_ffmpeg_binary(), "-y", "-i", str(file_path),
                "-vn", "-c:a", "libmp3lame", "-b:a", "96k", "-ar", "44100",
                str(temp_audio)
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return temp_audio, True
        return file_path, False

    def _call_gemini_with_resilience(
        self,
        audio_file_upload,
        prompt: str,
        model: str,
        system_prompt: Optional[str] = None,
    ) -> str:
        last_error = None
        for attempt in range(1, 4):
            try:
                response = self.client.models.generate_content(
                    model=model,
                    contents=[audio_file_upload, prompt],
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=None if model == GEMINI_HYDROGEN_MODEL else 0.3,
                    ),
                )
                if response.text:
                    return response.text
            except Exception as exc:
                message = str(exc)
                if "503" not in message and "UNAVAILABLE" not in message and "429" not in message:
                    raise
                last_error = exc
                if attempt < 3:
                    time.sleep(3 * attempt)
        raise last_error or RuntimeError("Gemini no devolvió una guía de estudio.")

    def analyze_audio(
        self,
        audio_path: Path,
        subject: str = "Clase",
        date_str: str = "",
        model: Optional[str] = None,
        language: Optional[str] = "auto",
    ) -> tuple[str, str]:
        """
        Sube el audio/video a Gemini, analiza la clase y devuelve: (markdown_guia, resumen_tts)
        """
        if not audio_path.exists():
            raise FileNotFoundError(f"El archivo no existe: {audio_path}")

        selected_model = model or self.default_model

        # 1. Si es video, extraer solo el audio
        proc_path, is_temp = self._extract_audio_if_video(audio_path)

        try:
            # 2. Subir a Gemini File API
            audio_file_upload = self.client.files.upload(file=str(proc_path))

            while audio_file_upload.state.name == "PROCESSING":
                time.sleep(2)
                audio_file_upload = self.client.files.get(name=audio_file_upload.name)

            if audio_file_upload.state.name == "FAILED":
                raise RuntimeError(f"Error procesando el archivo en Gemini: {audio_file_upload.error.message}")

            # 3. Formular prompt según el idioma solicitado
            system_prompt, prompt = get_prompts(
                subject=subject,
                date_str=date_str or time.strftime("%Y-%m-%d"),
                language=language or "auto",
            )

            # 4. Invocar modelo seleccionado con reintentos
            full_text = self._call_gemini_with_resilience(
                audio_file_upload,
                prompt,
                model=selected_model,
                system_prompt=system_prompt,
            )

            # 5. Limpieza del archivo subido en Google Cloud
            try:
                self.client.files.delete(name=audio_file_upload.name)
            except Exception:
                pass

        finally:
            if is_temp and proc_path.exists():
                proc_path.unlink(missing_ok=True)

        return split_analysis(full_text)
