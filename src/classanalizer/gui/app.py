from pathlib import Path
from typing import Optional, Dict, Any

from classanalizer.recorder import AudioRecorder
from classanalizer.analyzer_factory import (
    fallback_models_for_provider,
    list_models_for_provider,
    normalize_provider,
    validate_provider_key,
    create_analyzer,
)
from classanalizer.exporter import Exporter
from classanalizer.config import (
    AI_PROVIDER,
    ANTHROPIC_API_KEY,
    ANTHROPIC_MODEL,
    DEEPSEEK_API_KEY,
    DEEPSEEK_MODEL,
    GEMINI_API_KEY,
    GEMINI_HYDROGEN_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    OUTPUT_DIR,
)
from classanalizer.platform_utils import open_in_system_viewer


def get_configured_api_key(provider: str) -> str:
    """Devuelve únicamente la clave configurada para un proveedor."""
    return {
        "gemini": GEMINI_API_KEY,
        "anthropic": ANTHROPIC_API_KEY,
        "openai": OPENAI_API_KEY,
        "deepseek": DEEPSEEK_API_KEY,
    }[provider].strip()


def get_configured_model(provider: str) -> str:
    """Devuelve el modelo predeterminado del proveedor."""
    return {
        "gemini": GEMINI_HYDROGEN_MODEL,
        "anthropic": ANTHROPIC_MODEL or "claude-sonnet-5",
        "openai": OPENAI_MODEL,
        "deepseek": DEEPSEEK_MODEL or "deepseek-v4-flash",
    }[provider]


def get_models_for_ui(provider: str, api_key: str) -> list[dict[str, Any]]:
    """Obtiene modelos remotos y conserva opciones conocidas si falla la red."""
    if provider == "gemini":
        return [
            model for model in fallback_models_for_provider(provider)
            if model["id"] == GEMINI_HYDROGEN_MODEL
        ]
    if not api_key:
        return fallback_models_for_provider(provider)
    try:
        return list_models_for_provider(provider, api_key=api_key)
    except Exception:
        return fallback_models_for_provider(provider)


class DesktopBridgeApi:
    def get_initial_state(self) -> Dict[str, Any]:
        """Devuelve el estado inicial del sistema al cargar la UI."""
        return {
            **self.get_provider_state(AI_PROVIDER),
            "output_dir": str(OUTPUT_DIR),
            "is_recording": AudioRecorder.is_recording(),
            "active_session": AudioRecorder.get_session_info(),
        }

    def get_provider_state(
        self,
        provider: str,
    ) -> Dict[str, Any]:
        """Devuelve modelos y estado de credenciales para el proveedor elegido."""
        selected_provider = normalize_provider(provider)
        configured_key = get_configured_api_key(selected_provider)
        return {
            "provider": selected_provider,
            "has_api_key": bool(configured_key),
            "model": get_configured_model(selected_provider),
            "available_models": get_models_for_ui(selected_provider, configured_key),
        }

    def validate_api_key(self, provider: str) -> Dict[str, Any]:
        """Valida la clave configurada y devuelve su estado y sus modelos."""
        selected_provider = normalize_provider(provider)
        api_key = get_configured_api_key(selected_provider)
        if not api_key:
            return {"is_valid": False}
        is_valid, _ = validate_provider_key(selected_provider, api_key)
        result: Dict[str, Any] = {"is_valid": is_valid}
        if is_valid:
            result["models"] = get_models_for_ui(selected_provider, api_key)
        return result

    def start_recording(self, subject: str, source: str) -> Dict[str, Any]:
        try:
            session = AudioRecorder.start_recording(subject=subject, source=source)
            return {"status": "success", "session": session}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def get_recording_status(self) -> Dict[str, Any]:
        session = AudioRecorder.get_session_info()
        return {
            "is_recording": AudioRecorder.is_recording(),
            "session": session
        }

    def stop_recording_and_process(self) -> Dict[str, Any]:
        try:
            session = AudioRecorder.stop_recording()
            return {"status": "success", "session": session}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def run_analysis(
        self,
        file_path: str,
        subject: str,
        model: Optional[str] = None,
        provider: Optional[str] = None,
        language: Optional[str] = "auto",
    ) -> Dict[str, Any]:
        """Procesa un archivo con el proveedor y modelo seleccionados."""
        try:
            path_obj = Path(file_path).resolve()
            if not path_obj.exists():
                return {"status": "error", "message": f"El archivo no existe: {file_path}"}

            safe_subject = "".join(c for c in subject if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_")
            if not safe_subject:
                safe_subject = path_obj.stem

            out_dir = OUTPUT_DIR / safe_subject / time_now_date()
            out_dir.mkdir(parents=True, exist_ok=True)

            selected_provider = normalize_provider(provider)
            if selected_provider == "gemini":
                model = GEMINI_HYDROGEN_MODEL
            analyzer = create_analyzer(
                provider=selected_provider,
                api_key=get_configured_api_key(selected_provider),
                model=model,
            )
            markdown_text, tts_text = analyzer.analyze_audio(
                path_obj,
                subject=subject,
                model=model,
                language=language,
            )

            md_file = out_dir / "guia_estudio.md"
            pdf_file = out_dir / "guia_estudio.pdf"
            tts_file = out_dir / "resumen_audio.mp3"

            Exporter.export_markdown(markdown_text, md_file)
            Exporter.export_pdf(markdown_text, pdf_file, language=language)
            tts_audio = Exporter.export_tts_audio(tts_text, tts_file, language=language)

            return {
                "status": "success",
                "artifacts": {
                    "markdown_file": str(md_file),
                    "markdown_content": markdown_text,
                    "pdf_file": str(pdf_file),
                    "tts_audio_file": str(tts_audio) if tts_audio else None,
                    "tts_text": tts_text,
                    "output_dir": str(out_dir)
                }
            }
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def open_path_in_system(self, target_path: str):
        """Abre un archivo o carpeta en el visor predeterminado del sistema operativo."""
        return open_in_system_viewer(target_path)


def time_now_date() -> str:
    import datetime
    return datetime.datetime.now().strftime("%Y-%m-%d")


def launch_gui() -> None:
    try:
        import tkinter as tk
    except ImportError as error:
        raise SystemExit(
            "La interfaz requiere Python con Tcl/Tk. En Arch instala tk. "
            "Consulta las dependencias de tu distribución en el README."
        ) from error

    from classanalizer.gui.window import DesktopWindow

    try:
        root = tk.Tk(className="ClassAnalizer")
    except tk.TclError as error:
        raise SystemExit(f"No se pudo iniciar la interfaz de ClassAnalizer: {error}") from error

    DesktopWindow(root, DesktopBridgeApi())
    root.mainloop()


if __name__ == "__main__":
    launch_gui()
