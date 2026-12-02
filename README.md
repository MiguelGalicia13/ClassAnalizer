# 🎓 ClassAnalizer

**Español** | [English](README_EN.md)

**ClassAnalizer** es un asistente y grabador inteligente para clases virtuales (Google Meet, Zoom, Teams) o presenciales. Funciona en Linux (PipeWire/PulseAudio) y en Windows 10/11 x64 (WASAPI Loopback). Procesa el audio con **Google Gemini**, **Anthropic Claude** o **DeepSeek**, generando automáticamente guías de estudio completas en Markdown, PDF y narraciones en audio (TTS).

Cuenta tanto con una **Aplicación de Escritorio Gráfica (GUI)** moderna como con una **CLI** y una **Skill para OpenClaw**.

---

## ✨ Características Principales

- 🖥️ **Aplicación de Escritorio Moderna:** Interfaz visual con pestañas para **Grabar en Vivo** (cronómetro en tiempo real, ondas de audio, selector de fuente) o **Importar Grabaciones** (arrastrar/seleccionar archivos con optimización automática de videos `.mp4`).
- 🎙️ **Captura multiplataforma:** Linux usa PipeWire/PulseAudio y Windows captura la salida del sistema mediante WASAPI Loopback, con opción de mezclar el micrófono.
- 🧠 **Análisis con IA:** Usa Gemini con audio nativo, o Claude y DeepSeek con transcripción local mediante `faster-whisper`.
- 📄 **Guía de Estudio en Markdown (`.md`):** Resumen ejecutivo, cronología, desarrollo conceptual a fondo, glosario y banco de preguntas tipo examen.
- 📕 **Documento PDF Maquetado (`.pdf`):** Estilo académico listo para imprimir o leer.
- 🔊 **Resumen Narrado en Audio (`.mp3`):** Síntesis de voz neuronal (TTS en español) para repasar escuchando.
- 🤖 **Skill para OpenClaw:** Control por voz y chat desde Telegram, WhatsApp o CLI.

---

## 🚀 Inicio Rápido

### Windows portable (10/11 x64)

Descarga el ZIP de Windows desde la sección **Releases**, extráelo en una carpeta y ejecuta `ClassAnalizer.bat`. El paquete incluye `uv.exe`: en el primer inicio descargará Python 3.12 y las dependencias dentro del entorno de usuario, sin instalar Python ni solicitar permisos de administrador. Se necesita conexión a Internet durante esa primera ejecución y el runtime de Microsoft Edge WebView2 para la interfaz.

Antes de iniciar, configura las claves localmente:

```bat
copy .env.example .env
notepad .env
```

También puedes usar `ClassAnalizer-Silent.vbs` para iniciar la GUI sin mostrar una consola. La grabación `meet` usa WASAPI Loopback, `mic` usa el micrófono predeterminado y `both` mezcla ambas fuentes; no requiere VB-Cable. En Windows los PDF se generan con `xhtml2pdf` y `imageio-ffmpeg` aporta el conversor multimedia incluido en el entorno portable.

Para Linux se conserva WeasyPrint y la instalación de dependencias del sistema indicada a continuación.

### 1. Instalar dependencias del sistema

Para una instalación nativa en Linux, instala las herramientas de captura de audio, conversión multimedia, renderizado de PDF y notificaciones según tu distribución.

#### Arch Linux, Manjaro y EndeavourOS

```bash
sudo pacman -Syu --needed python uv ffmpeg pipewire pipewire-pulse wireplumber libnotify pango cairo gdk-pixbuf2 libffi
```

#### Debian, Ubuntu, Linux Mint y derivados

```bash
sudo apt update
sudo apt install -y python3 python3-venv curl ffmpeg pipewire pipewire-pulse wireplumber \
  pulseaudio-utils libnotify-bin libcairo2 libpango-1.0-0 libpangoft2-1.0-0 \
  libharfbuzz-subset0 libffi-dev
```

#### Fedora

```bash
sudo dnf install -y python3 curl ffmpeg pipewire pipewire-pulseaudio wireplumber \
  pulseaudio-utils libnotify pango cairo gdk-pixbuf2 libffi
```

Si `ffmpeg` no está disponible en los repositorios habilitados, instala primero RPM Fusion y repite el comando:

```bash
sudo dnf install -y https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-$(rpm -E %fedora).noarch.rpm
```

#### openSUSE Tumbleweed y Leap

```bash
sudo zypper install -y python3 curl ffmpeg pipewire pipewire-pulseaudio wireplumber \
  pulseaudio-utils libnotify-tools pango cairo gdk-pixbuf libffi
```

En otras distribuciones, instala los equivalentes de `ffmpeg`, `pipewire` o `pulseaudio`, `wireplumber`, `pango` y `libffi` con su gestor de paquetes.

### 2. Preparar Python y el entorno del proyecto

En distribuciones donde `uv` no esté disponible como paquete, instálalo con su instalador oficial:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Desde la raíz del repositorio, instala Python 3.14 y las dependencias bloqueadas:

```bash
uv python install 3.14
uv sync
```

Comprueba que el servidor de audio esté activo antes de grabar. Puedes verificarlo con `pactl info`; debe mostrar un servidor PulseAudio o PulseAudio sobre PipeWire.

### 3. Configurar la API Key del proveedor

Copia `.env.example` a `.env` y configura `AI_PROVIDER=gemini`, `AI_PROVIDER=anthropic` o `AI_PROVIDER=deepseek` junto con la clave del proveedor elegido. Las claves se obtienen en [Google AI Studio](https://aistudio.google.com/app/apikey), [Anthropic Console](https://console.anthropic.com/settings/keys) o [DeepSeek Platform](https://platform.deepseek.com/api_keys):

```bash
cp .env.example .env
```

Para Claude o DeepSeek, `faster-whisper` descargará automáticamente el modelo configurado en `WHISPER_MODEL` (por defecto `large-v3`) la primera vez que se analice una grabación. Puedes usar `medium`, `small` o `base` si necesitas reducir el consumo de espacio y memoria.

### 4. Lanzar la Aplicación de Escritorio

```bash
uv run classanalizer gui
# o simplemente:
uv run classanalizer
```

Dentro de la aplicación podrás:
1. **Grabar en Vivo:** Asigna nombre a la materia, elige la fuente de audio y pulsa *Iniciar Grabación*. Verás el cronómetro en tiempo real (`00:00:00`) y podrás detenerla cuando termine la clase para generar tu guía al instante.
2. **Importar Grabación:** Selecciona un archivo de audio o video (`.mp4`, `.mkv`, `.mp3`, etc.). La app optimizará el video extrayendo el audio y lo enviará al proveedor seleccionado con un solo clic.
3. **Explorar Resultados:** Abre el PDF directamente en tu visor, reproduce el audio TTS o consulta la guía en Markdown.

### 5. Instalar el Lanzador de Escritorio en Linux (.desktop)

Para integrar ClassAnalizer en tu entorno de escritorio (GNOME, KDE, XFCE, Rofi, etc.) y tener el comando `classanalizer` disponible en tu terminal:

```bash
bash install.sh
```

Este script automatiza:
- El enlace simbólico en `~/.local/bin/classanalizer`.
- La instalación del icono SVG en `~/.local/share/icons/hicolor/scalable/apps/classanalizer.svg`.
- El archivo de acceso directo `classanalizer.desktop` en `~/.local/share/applications/`.
- La actualización de la base de datos de aplicaciones y caché de iconos.

---

## 🛠️ Compilación y Empaquetado

### Construir paquetes distribuibles (.whl y .tar.gz)
```bash
uv build
```
Los artefactos se generarán en la carpeta `dist/`.

### Instalación nativa en Arch Linux (PKGBUILD)
Si utilizas Arch Linux o derivados (Manjaro, EndeavourOS):
```bash
makepkg -si
```

---

## 💻 Uso desde Terminal (CLI)

- **Grabar una clase en segundo plano:**
  ```bash
  uv run classanalizer start "Redes_de_Computadoras"
  ```
- **Ver cronómetro y estado en tiempo real:**
  ```bash
  uv run classanalizer watch
  ```
- **Detener y procesar la guía:**
  ```bash
  uv run classanalizer stop
  ```
- **Analizar un archivo existente por comando:**
  ```bash
  uv run classanalizer analyze /ruta/a/clase.mp4 --subject "Teoria_de_Sistemas"
  ```
- **Analizar con Anthropic Claude:**
  ```bash
  uv run classanalizer analyze /ruta/a/clase.mp4 \
    --provider anthropic --model claude-sonnet-5 --subject "Teoria_de_Sistemas"
    ```
- **Analizar con DeepSeek:**
  ```bash
  uv run classanalizer analyze /ruta/a/clase.mp4 \
    --provider deepseek --model deepseek-v4-flash --subject "Teoria_de_Sistemas"
  ```
- **Validar la clave y listar modelos accesibles:**
  ```bash
  uv run classanalizer validate --provider deepseek
  ```

---

## 🤖 Integración con OpenClaw
Consulta la carpeta [`openclaw_skill/`](openclaw_skill/) para usar ClassAnalizer con tu agente personal.

---

## 📄 Licencia

Este proyecto está distribuido bajo los términos de la Licencia **MIT**. Consulta el archivo [LICENSE](LICENSE) para más información.
