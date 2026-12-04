import asyncio
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Optional
import markdown
import edge_tts

from classanalizer.config import TTS_VOICE, get_tts_voice
from classanalizer.platform_utils import IS_WINDOWS

logger = logging.getLogger(__name__)

ACADEMIC_CSS = """
@page {
    size: A4;
    margin: 20mm 15mm 20mm 15mm;
    @bottom-center {
        content: "Página " counter(page) " de " counter(pages);
        font-size: 9pt;
        color: #718096;
        font-family: system-ui, -apple-system, sans-serif;
    }
}

body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    line-height: 1.6;
    color: #2d3748;
    font-size: 11pt;
}

h1 {
    color: #1a365d;
    font-size: 20pt;
    border-bottom: 2px solid #3182ce;
    padding-bottom: 6px;
    margin-top: 0;
    margin-bottom: 12px;
}

h2 {
    color: #2b6cb0;
    font-size: 14pt;
    margin-top: 20px;
    margin-bottom: 8px;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 4px;
}

h3 {
    color: #2d3748;
    font-size: 12pt;
    margin-top: 14px;
    margin-bottom: 6px;
}

ul, ol {
    margin-top: 4px;
    margin-bottom: 12px;
    padding-left: 24px;
}

li {
    margin-bottom: 4px;
}

strong {
    color: #1a202c;
}

code {
    background-color: #edf2f7;
    padding: 2px 5px;
    border-radius: 4px;
    font-family: "Courier New", Courier, monospace;
    font-size: 9.5pt;
}

pre {
    background-color: #2d3748;
    color: #f7fafc;
    padding: 12px;
    border-radius: 6px;
    overflow-x: auto;
    font-size: 9.5pt;
}

pre code {
    background-color: transparent;
    color: inherit;
    padding: 0;
}

blockquote {
    border-left: 4px solid #3182ce;
    margin: 12px 0;
    padding: 8px 16px;
    background-color: #ebf8ff;
    color: #2c5282;
    border-radius: 0 6px 6px 0;
}

hr {
    border: none;
    border-top: 1px solid #e2e8f0;
    margin: 18px 0;
}
"""

XHTML2PDF_CSS = """
@page {
    size: A4;
    margin: 20mm 15mm 20mm 15mm;
    @frame footer_frame {
        -pdf-frame-content: footerContent;
        left: 15mm;
        width: 180mm;
        top: 275mm;
        height: 10mm;
    }
}

body {
    font-family: Helvetica, Arial, sans-serif;
    line-height: 1.45;
    color: #2d3748;
    font-size: 11pt;
}

h1 {
    color: #1a365d;
    font-size: 20pt;
    border-bottom: 2px solid #3182ce;
    padding-bottom: 6px;
    margin-top: 0;
}

h2 {
    color: #2b6cb0;
    font-size: 14pt;
    margin-top: 18px;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 4px;
}

h3 { color: #2d3748; font-size: 12pt; }
code { font-family: Courier, monospace; font-size: 9.5pt; }
blockquote { border-left: 4px solid #3182ce; padding-left: 12px; color: #2c5282; }

#footerContent {
    color: #718096;
    font-size: 9pt;
    text-align: center;
}
"""

class Exporter:
    @staticmethod
    def export_markdown(markdown_content: str, output_path: Path) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(markdown_content, encoding="utf-8")
        return output_path

    @staticmethod
    def export_pdf(markdown_content: str, output_path: Path, language: Optional[str] = "auto") -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Convertir Markdown a HTML con extensiones de tablas y bloques de código
        html_body = markdown.markdown(
            markdown_content,
            extensions=["extra", "codehilite", "nl2br", "sane_lists", "toc"]
        )
        lang_code = "en" if language and language.lower().startswith("en") else "es"
        title = "Study Guide" if lang_code == "en" else "Guía de Estudio"
        page_label = "Page" if lang_code == "en" else "Página"
        of_label = "of" if lang_code == "en" else "de"
        
        if IS_WINDOWS:
            full_html = f"""<!DOCTYPE html>
<html lang="{lang_code}">
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>{XHTML2PDF_CSS}</style>
</head>
<body>
<div id="footerContent">{page_label} <pdf:pagenumber/> {of_label} <pdf:pagecount/></div>
{html_body}
</body>
</html>"""
            from xhtml2pdf import pisa

            with output_path.open("wb") as pdf_file:
                result = pisa.CreatePDF(full_html, dest=pdf_file, encoding="utf-8")
            if result.err:
                raise RuntimeError("xhtml2pdf no pudo generar el documento PDF.")
            return output_path

        full_html = f"""<!DOCTYPE html>
<html lang="{lang_code}">
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>{ACADEMIC_CSS}</style>
</head>
<body>
{html_body}
</body>
</html>"""

        # WeasyPrint se importa únicamente en Linux para no exigir Pango/Cairo
        # a la distribución portable de Windows.
        import weasyprint

        weasyprint.HTML(string=full_html).write_pdf(target=str(output_path))
        return output_path

    @staticmethod
    def export_tts_audio(
        text: str,
        output_path: Path,
        voice: Optional[str] = None,
        language: Optional[str] = "auto",
    ) -> Optional[Path]:
        """Guarda el MP3 completo o devuelve None si falla la síntesis."""
        selected_voice = voice or get_tts_voice(language=language, text=text)

        async def _synthesize(target: Path) -> None:
            communicate = edge_tts.Communicate(text, selected_voice)
            await communicate.save(str(target))

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=output_path.parent) as directory:
                temporary_audio = Path(directory) / output_path.name
                asyncio.run(_synthesize(temporary_audio))
                if not temporary_audio.stat().st_size:
                    raise RuntimeError("El servicio de voz devolvió un MP3 vacío.")
                temporary_audio.replace(output_path)
        except Exception as exc:
            logger.warning("No se pudo generar el resumen narrado (%s).", type(exc).__name__)
            return None
        return output_path

