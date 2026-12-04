import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Optional


def split_analysis(full_text: str) -> tuple[str, str]:
    """Separa la guía Markdown del resumen para narración."""
    pattern = re.compile(
        r"## 🎙️ RESUMEN_TTS_INICIO\s*(.*?)\s*## 🎙️ RESUMEN_TTS_FIN",
        re.DOTALL,
    )
    summary = pattern.search(full_text)
    if summary:
        return pattern.sub("", full_text).strip(), summary.group(1).strip()
    return full_text.strip(), "Resumen de la clase: " + full_text[:400].replace("#", "")


class BaseAnalyzer(ABC):
    """Interfaz común para los proveedores de análisis de clases."""

    @abstractmethod
    def analyze_audio(
        self,
        audio_path: Path,
        subject: str = "Clase",
        date_str: str = "",
        model: Optional[str] = None,
        language: Optional[str] = "auto",
    ) -> tuple[str, str]:
        """Analiza audio/video y devuelve (guía Markdown, resumen para TTS)."""

    @abstractmethod
    def validate_api_key(self) -> bool:
        """Verifica las credenciales del proveedor sin generar contenido."""

    @abstractmethod
    def list_available_models(self) -> list[dict[str, Any]]:
        """Devuelve los modelos accesibles para las credenciales configuradas."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Devuelve el nombre legible del proveedor."""
