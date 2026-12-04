# 🎓 ClassAnalizer

**Español** | [English](README_EN.md)

**ClassAnalizer** es un asistente y grabador inteligente para clases virtuales (Google Meet, Zoom, Teams) o presenciales. Funciona en Linux (PipeWire/PulseAudio) y en Windows 10/11 x64 (WASAPI Loopback). Procesa el audio con **Google Gemini**, **Anthropic Claude**, **OpenAI** o **DeepSeek** y genera guías de estudio en Markdown, PDF y narraciones en audio (TTS).

Cuenta tanto con una **Aplicación de Escritorio Gráfica (GUI)** moderna como con una **CLI** y una **Skill para OpenClaw**.

---

## ✨ Características Principales

- 🖥️ **Aplicación de escritorio:** Interfaz oscura de Tkinter con navegación lateral para grabar, importar archivos de audio o video y consultar resultados.
- 🎙️ **Captura multiplataforma:** Linux usa PipeWire/PulseAudio y Windows captura la salida del sistema mediante WASAPI Loopback, con opción de mezclar el micrófono.
- 🧠 **Análisis con IA:** Usa Gemini con audio nativo o Claude, OpenAI y DeepSeek con transcripción local mediante `faster-whisper`.
- 📄 **Guía de Estudio en Markdown (`.md`):** Resumen ejecutivo, cronología, desarrollo conceptual a fondo, glosario y banco de preguntas tipo examen.
- 📕 **Documento PDF Maquetado (`.pdf`):** Estilo académico listo para imprimir o leer.
- 🔊 **Resumen Narrado en Audio (`.mp3`):** Síntesis de voz neuronal (TTS en español) para repasar escuchando.
- 🤖 **Skill para OpenClaw:** Control por voz y chat desde Telegram, WhatsApp o CLI.

---

## 🚀 Inicio Rápido

### Windows portable (10/11 x64)

Descarga el ZIP de Windows desde la sección **Releases**, extráelo en una carpeta y ejecuta `ClassAnalizer.bat`. El paquete incluye `uv.exe`. En el primer inicio, `uv` prepara Python 3.12 con Tcl/Tk y las dependencias dentro del entorno de usuario. Esa primera ejecución requiere conexión a Internet y se realiza sin permisos de administrador.

Antes de iniciar, configura las claves localmente:

```bat
copy .env.example .env
notepad .env
```

También puedes usar `ClassAnalizer-Silent.vbs` para iniciar la GUI sin mostrar una consola. La grabación `meet` usa WASAPI Loopback, `mic` usa el micrófono predeterminado y `both` mezcla ambas fuentes; no requiere VB-Cable. En Windows los PDF se generan con `xhtml2pdf` y `imageio-ffmpeg` aporta el conversor multimedia incluido en el entorno portable.

Para Linux se conserva WeasyPrint y la instalación de dependencias del sistema indicada a continuación.

### 1. Instalar dependencias del sistema

Para una instalación nativa en Linux, instala las herramientas de captura de audio, conversión multimedia, renderizado de PDF y notificaciones según tu distribución. La interfaz usa `tkinter` y `ttk`, los módulos de Python para Tcl/Tk.

#### Arch Linux, Manjaro y EndeavourOS

```bash
sudo pacman -Syu --needed python tk uv ffmpeg pipewire pipewire-pulse wireplumber libnotify pango cairo gdk-pixbuf2 libffi
```

#### Debian, Ubuntu, Linux Mint y derivados

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-tk curl ffmpeg pipewire pipewire-pulse wireplumber \
  pulseaudio-utils libnotify-bin libcairo2 libpango-1.0-0 libpangoft2-1.0-0 \
  libharfbuzz-subset0 libffi-dev
```

#### Fedora

```bash
sudo dnf install -y python3 python3-tkinter curl ffmpeg pipewire pipewire-pulseaudio wireplumber \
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

En otras distribuciones, instala los equivalentes de `ffmpeg`, `pipewire` o `pulseaudio`, `wireplumber`, `pango` y `libffi` con su gestor de paquetes. En openSUSE y otras distribuciones, si usas el Python del sistema, instala también el paquete de Tkinter correspondiente a esa versión de Python.

### 2. Preparar Python y el entorno del proyecto

En distribuciones donde `uv` no esté disponible como paquete, instálalo con su instalador oficial:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Desde la raíz del repositorio, instala Python 3.14 y las dependencias bloqueadas:

```bash
uv python install 3.14
uv sync
uv run python -c "import tkinter; print(tkinter.TkVersion)"
```

Si el Python del sistema no puede cargar Tkinter, puedes usar el Python de `uv`, que incluye Tcl/Tk. Ejecuta `uv python install 3.14` y luego `uv sync --managed-python` para que el proyecto use ese intérprete. `bash install.sh` instala el acceso directo y el icono después de preparar el entorno.

En Linux, si el Tcl/Tk incluido con el Python de `uv` muestra todo el texto con una fuente pequeña de tamaño fijo, puedes cambiar al Python 3.14 del sistema con Tkinter instalado. Si ese intérprete está en `/usr/bin/python3`, ejecuta `uv sync --no-managed-python --python /usr/bin/python3` para recrear `.venv` con él.

Comprueba que el servidor de audio esté activo antes de grabar. Puedes verificarlo con `pactl info`; debe mostrar un servidor PulseAudio o PulseAudio sobre PipeWire.

### 3. Configurar la API Key del proveedor

Copia `.env.example` a `.env` y configura `AI_PROVIDER` como `gemini`, `anthropic`, `openai` o `deepseek`. La aplicación de escritorio carga el proveedor y su clave al abrirse desde `.env` o las variables de entorno. Puedes obtener una clave en [Google AI Studio](https://aistudio.google.com/app/apikey), [Anthropic Console](https://console.anthropic.com/settings/keys), [OpenAI Platform](https://platform.openai.com/api-keys) o [DeepSeek Platform](https://platform.deepseek.com/api_keys).

```bash
cp .env.example .env
```

Para Claude, OpenAI y DeepSeek, `faster-whisper` descargará automáticamente el modelo configurado en `WHISPER_MODEL` (por defecto `large-v3`) la primera vez que se analice una grabación. Puedes usar `medium`, `small` o `base` si necesitas reducir el consumo de espacio y memoria.

Gemini usa `gemini-4-hydrogen` por defecto. Para OpenAI, elige `gpt-6-luna` o `gpt-6.2-sol` en la GUI o con `OPENAI_MODEL`.

### 4. Lanzar la Aplicación de Escritorio

```bash
uv run classanalizer gui
# o simplemente:
uv run classanalizer
```

El encabezado mantiene visibles el proveedor, el modelo y el idioma de la interfaz y del análisis. La aplicación abre en español. Puedes elegir **English** en el selector **Idioma**. Cuando el proveedor tiene una clave configurada, pulsa **Validar clave** para comprobarla.

1. En **Grabar**, escribe la materia y pulsa **Iniciar grabación**. La fuente predeterminada es **Solo audio del sistema**. Puedes elegir el micrófono o ambas fuentes antes de iniciar. El cronómetro muestra el tiempo transcurrido. Pulsa **Detener y analizar** para generar la guía.
2. En **Importar**, pulsa **Elegir archivo** para seleccionar un audio o video (`.wav`, `.mp3`, `.mp4`, etc.). Ajusta la materia si hace falta y pulsa **Analizar archivo**.
3. **Resultados** se habilita cuando se genera una guía. Consulta el Markdown y el resumen narrado, abre el PDF o la carpeta de salida y reproduce el audio si está disponible.

En ventanas estrechas, los paneles de grabación se apilan y puedes desplazarte para llegar al temporizador y al botón de grabación.

Para personalizar el tema, modifica la paleta y el espaciado en [`src/classanalizer/gui/theme.py`](src/classanalizer/gui/theme.py). La función `apply()` define las fuentes y los estilos de los controles. Reinicia la aplicación para ver los cambios.

### 5. Instalar el Lanzador de Escritorio en Linux (.desktop)

Después de instalar las dependencias y comprobar Tcl/Tk, ejecuta desde la raíz del proyecto:

```bash
bash install.sh
```

Busca **ClassAnalizer** en el menú de aplicaciones para abrir la interfaz de Tkinter. El script instala el acceso directo, el icono y el enlace `~/.local/bin/classanalizer` para tu usuario. Si ya tenías un lanzador de una versión anterior, vuelve a ejecutar el script para actualizarlo.

Si la ventana no abre desde el menú, ejecuta `~/.local/bin/classanalizer gui` en una terminal para ver el mensaje de error.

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
