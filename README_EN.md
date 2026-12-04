# 🎓 ClassAnalizer

**[Español](README.md)** | **English**

**ClassAnalizer** is an intelligent assistant and recorder for virtual (Google Meet, Zoom, Teams) or in-person classes. It works on Linux (PipeWire/PulseAudio) and Windows 10/11 x64 (WASAPI Loopback). It processes audio with **Google Gemini**, **Anthropic Claude**, **OpenAI**, or **DeepSeek** and generates study guides in Markdown, PDF, and audio narrations (TTS).

It includes a modern **Graphical Desktop Application (GUI)**, a **CLI**, and a **Skill for OpenClaw**.

---

## ✨ Key Features

- 🖥️ **Desktop application:** Dark Tkinter interface with a sidebar for recording, importing audio or video files, and viewing results.
- 🎙️ **Cross-Platform Capture:** Linux uses PipeWire/PulseAudio and Windows captures system output via WASAPI Loopback, with an option to mix the microphone.
- 🧠 **AI-Powered Analysis:** Native audio processing with Gemini or local transcription via `faster-whisper` with Claude, OpenAI, and DeepSeek.
- 📄 **Study Guide in Markdown (`.md`):** Executive summary, timeline, in-depth conceptual development, glossary, and exam-style question bank.
- 📕 **Typeset PDF Document (`.pdf`):** Academic styling ready to print or read.
- 🔊 **Narrated Audio Summary (`.mp3`):** Neural text-to-speech synthesis (TTS) to study on the go.
- 🤖 **OpenClaw Skill:** Voice and chat control from Telegram, WhatsApp, or CLI.

---

## 🚀 Quick Start

### Windows Portable (10/11 x64)

Download the Windows ZIP from the **Releases** section, extract it to a folder, and run `ClassAnalizer.bat`. The package includes `uv.exe`. On the first launch, `uv` sets up Python 3.12 with Tcl/Tk and installs the dependencies in the user environment. This first run requires an internet connection and works without administrator privileges.

Before starting, configure your API keys locally:

```bat
copy .env.example .env
notepad .env
```

You can also use `ClassAnalizer-Silent.vbs` to launch the GUI without displaying a console window. Recording modes: `meet` captures system audio via WASAPI Loopback, `mic` uses the default microphone, and `both` mixes both audio streams without requiring virtual audio cables (e.g. VB-Cable). On Windows, PDFs are generated with `xhtml2pdf` and `imageio-ffmpeg` provides the multimedia converter included in the portable environment.

For Linux, WeasyPrint and system package installation instructions are retained below.

---

### 1. Install System Dependencies (Linux)

For a native installation on Linux, install audio capture tools, multimedia conversion utilities, PDF rendering libraries, and notification services according to your distribution. The desktop interface uses Python's `tkinter` and `ttk` modules for Tcl/Tk.

#### Arch Linux, Manjaro, and EndeavourOS

```bash
sudo pacman -Syu --needed python tk uv ffmpeg pipewire pipewire-pulse wireplumber libnotify pango cairo gdk-pixbuf2 libffi
```

#### Debian, Ubuntu, Linux Mint, and derivatives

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

If `ffmpeg` is not available in default repositories, enable RPM Fusion first:

```bash
sudo dnf install -y https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-$(rpm -E %fedora).noarch.rpm
```

#### openSUSE Tumbleweed and Leap

```bash
sudo zypper install -y python3 curl ffmpeg pipewire pipewire-pulseaudio wireplumber \
  pulseaudio-utils libnotify-tools pango cairo gdk-pixbuf libffi
```

If you use the system Python on openSUSE, install the Tkinter package for that Python version as well.

---

### 2. Prepare Python and the Project Environment

On distributions where `uv` is not available as a package, install it using the official installer:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

From the repository root, install Python and locked dependencies:

```bash
uv sync
uv run python -c "import tkinter; print(tkinter.TkVersion)"
```

If the system Python cannot load Tkinter, use uv's Python, which includes Tcl/Tk. Run `uv python install 3.14` and then `uv sync --managed-python` to use that interpreter in the project. Run `bash install.sh` after preparing the environment to install the desktop entry and icon.

On Linux, if the Tcl/Tk bundled with uv's Python displays all text in a small fixed-size font, you can switch to a system Python 3.14 with Tkinter installed. If that interpreter is at `/usr/bin/python3`, run `uv sync --no-managed-python --python /usr/bin/python3` to recreate `.venv` with it.

Ensure your audio server is running before recording. On Linux, verify with `pactl info` (it should display a PulseAudio or PipeWire server).

---

### 3. Configure AI Provider API Keys

Copy `.env.example` to `.env` and set `AI_PROVIDER` to `gemini`, `anthropic`, `openai`, or `deepseek`. At startup, the desktop app loads the provider and its API key from `.env` or the environment. Get a key from [Google AI Studio](https://aistudio.google.com/app/apikey), [Anthropic Console](https://console.anthropic.com/settings/keys), [OpenAI Platform](https://platform.openai.com/api-keys), or [DeepSeek Platform](https://platform.deepseek.com/api_keys).

```bash
cp .env.example .env
```

For Claude, OpenAI, and DeepSeek, `faster-whisper` will automatically download the configured `WHISPER_MODEL` (default `large-v3`) during the first analysis. You can use `medium`, `small`, or `base` to reduce disk and memory consumption.

Gemini defaults to `gemini-4-hydrogen`. For OpenAI, choose `gpt-6-luna` or `gpt-6.2-sol` in the GUI or set `OPENAI_MODEL`.

---

### 4. Launch Desktop Application

```bash
uv run classanalizer gui
# or simply:
uv run classanalizer
```

The header keeps the provider, model, and language visible. The app starts in Spanish. Choose **English** from the **Idioma** selector to switch the interface and analysis language. When the provider has a key configured, click **Validate key** to check it.

1. In **Record**, enter the subject and click **Start recording**. The default source is **System audio only**. You can select the microphone or both sources before starting. The timer shows the elapsed time. Click **Stop and analyze** to generate the study guide.
2. In **Import**, click **Choose file** to select an audio or video file (`.wav`, `.mp3`, `.mp4`, etc.). Adjust the subject if needed and click **Analyze file**.
3. **Results** becomes available when the guide is generated. Read the Markdown and narrated summary, open the PDF or output folder, and play the audio when available.

In narrow windows, the recording panels stack and you can scroll to reach the timer and recording button.

To customize the theme, edit the palette and spacing in [`src/classanalizer/gui/theme.py`](src/classanalizer/gui/theme.py). The `apply()` function defines the fonts and control styles. Restart the application to see the changes.

---

### 5. Install Desktop Launcher on Linux (.desktop)

After installing the dependencies and checking Tcl/Tk, run this command from the project root:

```bash
bash install.sh
```

Find **ClassAnalizer** in your applications menu to open the Tkinter interface. The script installs the desktop entry, icon, and `~/.local/bin/classanalizer` symlink for your user account. If you already have a launcher from a previous version, rerun the script to update it.

If the window does not open from the menu, run `~/.local/bin/classanalizer gui` in a terminal to see the error message.

---

## 🛠️ Build and Packaging

### Build Distribution Packages (.whl and .tar.gz)
```bash
uv build
```
Artifacts will be generated in `dist/`.

### Native Installation on Arch Linux (PKGBUILD)
```bash
makepkg -si
```

---

## 💻 Terminal Usage (CLI)

- **Record a class in the background:**
  ```bash
  uv run classanalizer start "Computer_Networks"
  ```
- **Real-time monitor & stopwatch:**
  ```bash
  uv run classanalizer watch
  ```
- **Stop recording and generate study guide:**
  ```bash
  uv run classanalizer stop
  ```
- **Analyze an existing media file via CLI:**
  ```bash
  uv run classanalizer analyze /path/to/class.mp4 --subject "Systems_Theory"
  ```
- **Analyze with Anthropic Claude:**
  ```bash
  uv run classanalizer analyze /path/to/class.mp4 \
    --provider anthropic --model claude-sonnet-5 --subject "Systems_Theory"
  ```
- **Analyze with DeepSeek:**
  ```bash
  uv run classanalizer analyze /path/to/class.mp4 \
    --provider deepseek --model deepseek-v4-flash --subject "Systems_Theory"
  ```
- **Validate API key and list available models:**
  ```bash
  uv run classanalizer validate --provider deepseek
  ```

---

## 🤖 OpenClaw Integration

See the [`openclaw_skill/`](openclaw_skill/) directory to use ClassAnalizer with your personal AI agent.

---

## 📄 License

This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for details.
