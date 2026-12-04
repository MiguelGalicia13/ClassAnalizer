"""Analizador de clases mediante la API compatible de DeepSeek."""

import json
import re
import time
from pathlib import Path
from typing import Any, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from openai import (
    APIStatusError,
    AuthenticationError,
    OpenAI,
    PermissionDeniedError,
    RateLimitError,
)

from classanalizer.base_analyzer import BaseAnalyzer
from classanalizer.config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL
from classanalizer.prompts import get_prompts
from classanalizer.transcriber import Transcriber


class DeepSeekAnalyzer(BaseAnalyzer):
    """Analiza clases con DeepSeek después de transcribirlas localmente."""

    DEEPSEEK_BASE_URL = "https://api.deepseek.com"
    BALANCE_ENDPOINT = f"{DEEPSEEK_BASE_URL}/user/balance"

    CURRENT_MODELS = ("deepseek-v4-flash", "deepseek-v4-pro")
    LEGACY_MODELS = ("deepseek-chat", "deepseek-reasoner")

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or DEEPSEEK_API_KEY
        if not self.api_key:
            raise ValueError(
                "No se encontró DEEPSEEK_API_KEY. Configúrala en el archivo .env o en tus variables de entorno.\n"
                "Puedes obtener tu clave en: https://platform.deepseek.com/api_keys"
            )

        self.default_model = model or DEEPSEEK_MODEL or "deepseek-v4-flash"
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.DEEPSEEK_BASE_URL,
        )
        self._transcriber = Transcriber()

    @property
    def provider_name(self) -> str:
        return "DeepSeek"

    def validate_api_key(self) -> bool:
        """Valida la clave listando modelos sin ejecutar una inferencia."""
        try:
            self.client.models.list()
            return True
        except (AuthenticationError, PermissionDeniedError):
            return False
        except Exception:
            return False

    def list_available_models(self) -> list[dict[str, Any]]:
        """Consulta los modelos actualmente accesibles para la clave."""
        try:
            result = self.client.models.list()
            return [
                {
                    "id": model.id,
                    "name": self._format_model_name(model.id),
                }
                for model in result.data
            ]
        except Exception as exc:
            raise RuntimeError(f"Error obteniendo modelos de DeepSeek: {exc}") from exc

    @staticmethod
    def _format_model_name(model_id: str) -> str:
        names = {
            "deepseek-v4-flash": "DeepSeek V4 Flash (Recomendado)",
            "deepseek-v4-pro": "DeepSeek V4 Pro (Máxima precisión)",
            "deepseek-chat": "DeepSeek Chat (legacy)",
            "deepseek-reasoner": "DeepSeek Reasoner (legacy)",
        }
        return names.get(model_id, model_id)

    def get_balance(self) -> dict[str, Any]:
        """Obtiene disponibilidad y saldos desde el endpoint oficial de DeepSeek."""
        request = Request(
            self.BALANCE_ENDPOINT,
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="GET",
        )
        try:
            with urlopen(request, timeout=10) as response:
                payload = json.load(response)
        except HTTPError as exc:
            if exc.code in (401, 403):
                raise ValueError("La API key de DeepSeek es inválida o no tiene permisos.") from exc
            raise RuntimeError(
                f"Error consultando el saldo de DeepSeek (HTTP {exc.code})."
            ) from exc
        except URLError as exc:
            raise RuntimeError(f"No se pudo consultar el saldo de DeepSeek: {exc.reason}") from exc
        except (TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError("DeepSeek devolvió una respuesta de saldo inválida o agotó el tiempo de espera.") from exc

        if not isinstance(payload, dict):
            raise RuntimeError("DeepSeek devolvió un formato de saldo inesperado.")
        return payload

    @staticmethod
    def _unique_models(models: list[str]) -> list[str]:
        seen: set[str] = set()
        unique: list[str] = []
        for model in models:
            if model not in seen:
                seen.add(model)
                unique.append(model)
        return unique

    def _call_deepseek_with_resilience(
        self,
        transcript: str,
        prompt: str,
        primary_model: str,
        system_prompt: Optional[str] = None,
    ) -> str:
        """Invoca DeepSeek con reintentos y fallback entre modelos."""
        models_to_try = self._unique_models(
            [primary_model, *self.CURRENT_MODELS, *self.LEGACY_MODELS]
        )
        user_content = (
            "A continuación se encuentra la transcripción completa de una clase grabada / "
            "The following is the full lecture transcript:\n\n"
            f"---\n{transcript}\n---\n\n{prompt}"
        )
        last_error: Optional[Exception] = None

        for model_name in models_to_try:
            for attempt in range(1, 4):
                try:
                    request_kwargs: dict[str, Any] = {
                        "model": model_name,
                        "messages": [
                            {
                                "role": "system",
                                "content": system_prompt or "You are an elite academic assistant.",
                            },
                            {"role": "user", "content": user_content},
                        ],
                        "max_tokens": 8192,
                    }
                    if model_name in self.CURRENT_MODELS:
                        request_kwargs["reasoning_effort"] = "high"
                        request_kwargs["extra_body"] = {"thinking": {"type": "enabled"}}

                    response = self.client.chat.completions.create(**request_kwargs)
                    if not response.choices:
                        last_error = RuntimeError(
                            f"DeepSeek no devolvió opciones para el modelo {model_name}."
                        )
                        continue

                    response_text = (response.choices[0].message.content or "").strip()
                    if response_text:
                        return response_text
                    last_error = RuntimeError(
                        f"DeepSeek no devolvió texto para el modelo {model_name}."
                    )
                except (AuthenticationError, PermissionDeniedError):
                    raise
                except RateLimitError as exc:
                    last_error = exc
                    time.sleep(3 * attempt)
                except APIStatusError as exc:
                    last_error = exc
                    if exc.status_code in (400, 404):
                        break
                    if exc.status_code in (429, 500, 503):
                        time.sleep(3 * attempt)
                        continue
                    raise

        raise last_error or RuntimeError("No se pudo obtener respuesta de DeepSeek.")

    def analyze_audio(
        self,
        audio_path: Path,
        subject: str = "Clase",
        date_str: str = "",
        model: Optional[str] = None,
        language: Optional[str] = "auto",
    ) -> tuple[str, str]:
        """Ejecuta el pipeline audio → Whisper → DeepSeek → entregables de texto."""
        if not audio_path.exists():
            raise FileNotFoundError(f"El archivo no existe: {audio_path}")

        selected_model = model or self.default_model
        transcript = self._transcriber.transcribe(audio_path, language=language)
        if len(transcript.strip()) < 50:
            raise RuntimeError(
                "La transcripción está vacía o es demasiado corta. "
                "Verifica que el archivo contenga voz legible."
            )

        system_prompt, prompt = get_prompts(
            subject=subject,
            date_str=date_str or time.strftime("%Y-%m-%d"),
            language=language or "auto",
        )
        full_text = self._call_deepseek_with_resilience(
            transcript,
            prompt,
            primary_model=selected_model,
            system_prompt=system_prompt,
        )

        tts_match = re.search(
            r"## 🎙️ RESUMEN_TTS_INICIO\s*(.*?)\s*## 🎙️ RESUMEN_TTS_FIN",
            full_text,
            re.DOTALL,
        )
        if tts_match:
            tts_text = tts_match.group(1).strip()
            clean_markdown = re.sub(
                r"## 🎙️ RESUMEN_TTS_INICIO.*?## 🎙️ RESUMEN_TTS_FIN",
                "",
                full_text,
                flags=re.DOTALL,
            ).strip()
        else:
            tts_text = "Resumen de la clase: " + full_text[:400].replace("#", "")
            clean_markdown = full_text.strip()

        return clean_markdown, tts_text
