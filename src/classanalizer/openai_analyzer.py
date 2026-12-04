import time
from pathlib import Path
from typing import Optional

from openai import APIConnectionError, APIStatusError, OpenAI

from classanalizer.analyzer_factory import fallback_models_for_provider
from classanalizer.base_analyzer import BaseAnalyzer, split_analysis
from classanalizer.config import OPENAI_API_KEY, OPENAI_MODEL
from classanalizer.prompts import get_prompts
from classanalizer.transcriber import Transcriber


class OpenAIAnalyzer(BaseAnalyzer):
    """Genera guías con OpenAI a partir de una transcripción local."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        api_key = api_key or OPENAI_API_KEY
        if not api_key:
            raise ValueError("Configura OPENAI_API_KEY en .env o en el entorno.")
        self.default_model = model or OPENAI_MODEL
        self.client = OpenAI(api_key=api_key, timeout=120)
        self._transcriber = Transcriber()

    @property
    def provider_name(self) -> str:
        return "OpenAI"

    def validate_api_key(self) -> bool:
        try:
            self.client.models.list(timeout=5)
        except (APIConnectionError, APIStatusError):
            return False
        return True

    def list_available_models(self) -> list[dict[str, str]]:
        try:
            available_ids = {model.id for model in self.client.models.list(timeout=5)}
        except APIStatusError as exc:
            raise RuntimeError(f"Error listando modelos de OpenAI (HTTP {exc.status_code}).") from exc

        supported = fallback_models_for_provider("openai")
        if self.default_model not in {model["id"] for model in supported}:
            supported.append({"id": self.default_model, "name": self.default_model})
        return [model for model in supported if model["id"] in available_ids]

    def analyze_audio(
        self,
        audio_path: Path,
        subject: str = "Clase",
        date_str: str = "",
        model: Optional[str] = None,
        language: Optional[str] = "auto",
    ) -> tuple[str, str]:
        transcript = self._transcriber.transcribe(audio_path, language=language)
        if len(transcript.strip()) < 50:
            raise RuntimeError("La transcripción está vacía o es demasiado corta.")

        system_prompt, prompt = get_prompts(
            subject=subject,
            date_str=date_str or time.strftime("%Y-%m-%d"),
            language=language or "auto",
        )
        try:
            response = self.client.responses.create(
                model=model or self.default_model,
                reasoning={"effort":"high"},
                instructions=system_prompt,
                input=f"{prompt}\n\n---\n{transcript}\n---",
                store=False,
            )
        except APIConnectionError as exc:
            raise RuntimeError("No se pudo conectar con OpenAI.") from exc
        except APIStatusError as exc:
            raise RuntimeError(f"Error al analizar con OpenAI (HTTP {exc.status_code}).") from exc

        text = response.output_text.strip()
        if response.status != "completed" or not text:
            raise RuntimeError("OpenAI no devolvió una guía completa.")
        return split_analysis(text)
