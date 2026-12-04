from typing import Any, Optional

from classanalizer.base_analyzer import BaseAnalyzer
from classanalizer.config import AI_PROVIDER, GEMINI_HYDROGEN_MODEL


GEMINI_FALLBACK_MODELS = [
    {"id": GEMINI_HYDROGEN_MODEL, "name": "Gemini 4 Hydrogen"},
]

ANTHROPIC_FALLBACK_MODELS = [
    {"id": "claude-sonnet-5", "name": "Claude Sonnet 5 (Recomendado)"},
    {"id": "claude-opus-5", "name": "Claude Opus 5 (Máxima capacidad)"},
    {"id": "claude-haiku-4-5-20251001", "name": "Claude Haiku 4.5 (Rápido)"},
]

DEEPSEEK_FALLBACK_MODELS = [
    {"id": "deepseek-v4-flash", "name": "DeepSeek V4 Flash (Recomendado)"},
    {"id": "deepseek-v4-pro", "name": "DeepSeek V4 Pro (Máxima precisión)"},
]

OPENAI_FALLBACK_MODELS = [
    {"id": "gpt-6-luna", "name": "GPT-6 Luna"},
    {"id": "gpt-6.2-sol", "name": "GPT-6.2 Sol"},
]

_PROVIDER_MODELS = {
    "gemini": GEMINI_FALLBACK_MODELS,
    "anthropic": ANTHROPIC_FALLBACK_MODELS,
    "openai": OPENAI_FALLBACK_MODELS,
    "deepseek": DEEPSEEK_FALLBACK_MODELS,
}
PROVIDERS = tuple(_PROVIDER_MODELS)


def normalize_provider(provider: Optional[str] = None) -> str:
    selected = (provider or AI_PROVIDER).lower().strip()
    aliases = {
        "google": "gemini",
        "claude": "anthropic",
        "deepseek-ai": "deepseek",
    }
    selected = aliases.get(selected, selected)
    if selected not in PROVIDERS:
        raise ValueError(
            f"Proveedor de IA no reconocido: '{selected}'. "
            f"Proveedores disponibles: {', '.join(PROVIDERS)}."
        )
    return selected


def create_analyzer(
    provider: Optional[str] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
) -> BaseAnalyzer:
    """Crea el analizador correspondiente al proveedor seleccionado."""
    selected = normalize_provider(provider)
    if selected == "deepseek":
        from classanalizer.deepseek_analyzer import DeepSeekAnalyzer

        return DeepSeekAnalyzer(api_key=api_key, model=model)

    if selected == "openai":
        from classanalizer.openai_analyzer import OpenAIAnalyzer

        return OpenAIAnalyzer(api_key=api_key, model=model)

    if selected == "anthropic":
        from classanalizer.claude_analyzer import ClaudeAnalyzer

        return ClaudeAnalyzer(api_key=api_key, model=model)

    from classanalizer.analyzer import GeminiAnalyzer

    return GeminiAnalyzer(api_key=api_key, model=model)


def validate_provider_key(
    provider: str,
    api_key: Optional[str] = None,
) -> tuple[bool, str]:
    """Valida una clave y devuelve (válida, mensaje)."""
    try:
        analyzer = create_analyzer(provider=provider, api_key=api_key)
        if analyzer.validate_api_key():
            return True, f"API key de {analyzer.provider_name} validada correctamente."
        return False, f"API key de {analyzer.provider_name} inválida o sin permisos."
    except ValueError as exc:
        return False, str(exc)
    except Exception as exc:
        return False, f"Error validando API key: {exc}"


def list_models_for_provider(
    provider: str,
    api_key: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Lista los modelos accesibles o devuelve opciones estáticas como fallback."""
    analyzer = create_analyzer(provider=provider, api_key=api_key)
    return analyzer.list_available_models()


def fallback_models_for_provider(provider: str) -> list[dict[str, str]]:
    """Devuelve modelos conocidos para mostrar cuando no hay conexión o API key."""
    selected = normalize_provider(provider)
    return [model.copy() for model in _PROVIDER_MODELS[selected]]


def get_provider_balance(
    provider: str,
    api_key: Optional[str] = None,
) -> dict[str, Any]:
    """Consulta saldo y disponibilidad cuando el proveedor lo soporta."""
    selected = normalize_provider(provider)
    if selected != "deepseek":
        raise ValueError("La consulta de saldo solo está disponible para DeepSeek.")

    analyzer = create_analyzer(provider=selected, api_key=api_key)
    return analyzer.get_balance()
