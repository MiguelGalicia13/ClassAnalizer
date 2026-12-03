import time
import tkinter as tk
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from typing import Any

from classanalizer.gui.app import DesktopBridgeApi

PROVIDERS = {"Google Gemini": "gemini", "Anthropic Claude": "anthropic", "OpenAI": "openai"}
MEDIA_FILES = "*.mp3 *.wav *.m4a *.mp4 *.mkv *.webm *.ogg *.aac *.flac *.mov *.avi"
Caption = tuple[str, str]


class DesktopWindow:
    def __init__(self, root: tk.Tk, api: DesktopBridgeApi) -> None:
        self.root = root
        self.api = api
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.job: Future[Any] | None = None
        self.caption_updates: list[tuple[tk.StringVar, Caption]] = []
        self.recording: dict[str, Any] | None = None
        self.artifacts: dict[str, Any] = {}
        self.has_key = False
        self.selected_file: Path | None = None
        self.language = tk.StringVar(root, "English")
        self.provider = tk.StringVar(root)
        self.model = tk.StringVar(root)
        self.source = tk.StringVar(root, "both")
        self.record_subject = tk.StringVar(root)
        self.import_subject = tk.StringVar(root)
        self.file_info = tk.StringVar(root)
        self.timer = tk.StringVar(root, "00:00:00")
        self.status = tk.StringVar(root)
        self.status_caption = ("Listo", "Ready")

        root.title("ClassAnalizer")
        root.geometry("760x550")
        root.minsize(650, 480)
        root.protocol("WM_DELETE_WINDOW", self._close)

        main = ttk.Frame(root, padding=16)
        main.pack(fill="both", expand=True)
        self._build_settings(main)
        self.tabs = ttk.Notebook(main)
        self.tabs.pack(fill="both", expand=True)
        self.tabs.enable_traversal()
        self._build_recording()
        self._build_import()
        self._build_results()

        self.progress = ttk.Progressbar(main, mode="indeterminate")
        self.progress.pack(side="right", pady=(8, 0))
        ttk.Label(main, textvariable=self.status).pack(side="left", pady=(8, 0))
        self._set_status(self.status_caption)
        self._update_timer()
        self._submit(self.api.get_initial_state, self._load_initial_state, (
            "Cargando configuración…", "Loading settings…"
        ))

    def _caption(self, text: Caption) -> tk.StringVar:
        variable = tk.StringVar(self.root, self._translate(text))
        self.caption_updates.append((variable, text))
        return variable

    def _translate(self, text: Caption) -> str:
        return text[0] if self.language.get() == "Español" else text[1]

    def _build_settings(self, main: ttk.Frame) -> None:
        settings = ttk.Frame(main, padding=(0, 0, 0, 12))
        settings.pack(fill="x")
        settings.columnconfigure(1, weight=1)

        language = ttk.Combobox(
            settings, textvariable=self.language, values=("English", "Español"),
            state="readonly", width=10,
        )
        language.grid(row=0, column=2, sticky="e", padx=(8, 0))
        language.bind("<<ComboboxSelected>>", self._update_language)

        ttk.Label(settings, textvariable=self._caption(("Proveedor", "Provider"))).grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        self.provider_box = ttk.Combobox(
            settings, textvariable=self.provider, values=tuple(PROVIDERS), state="readonly",
        )
        self.provider_box.grid(row=0, column=1, sticky="ew")
        self.provider_box.bind("<<ComboboxSelected>>", self._load_provider)

        ttk.Label(settings, textvariable=self._caption(("Modelo", "Model"))).grid(
            row=1, column=0, sticky="w", padx=(0, 8), pady=(6, 0)
        )
        self.model_box = ttk.Combobox(settings, textvariable=self.model, state="readonly")
        self.model_box.grid(row=1, column=1, sticky="ew", pady=(6, 0))
        self.validate_button = ttk.Button(
            settings, textvariable=self._caption(("Validar clave", "Validate key")),
            command=self._validate_key,
        )
        self.validate_button.grid(row=1, column=2, sticky="ew", padx=(8, 0), pady=(6, 0))

    def _build_recording(self) -> None:
        self.record_tab = ttk.Frame(self.tabs, padding=16)
        self.tabs.add(self.record_tab)
        subject = self._caption(("Materia", "Subject"))
        ttk.Label(self.record_tab, textvariable=subject).pack(anchor="w")
        self.record_entry = ttk.Entry(self.record_tab, textvariable=self.record_subject)
        self.record_entry.pack(fill="x", pady=(4, 12))

        self.sources = ttk.Labelframe(self.record_tab, padding=8)
        self.sources.pack(fill="x")
        self.source_buttons = []
        for value, caption in (
            ("both", ("Sistema y micrófono", "System audio and microphone")),
            ("meet", ("Solo audio del sistema", "System audio only")),
            ("mic", ("Solo micrófono", "Microphone only")),
        ):
            button = ttk.Radiobutton(
                self.sources, textvariable=self._caption(caption), variable=self.source, value=value,
            )
            button.pack(anchor="w", pady=2)
            self.source_buttons.append(button)

        controls = ttk.Frame(self.record_tab)
        controls.pack(fill="x", pady=(12, 0))
        ttk.Label(controls, textvariable=self.timer).pack(side="left")
        self.record_button = ttk.Button(controls, command=self._toggle_recording)
        self.record_button.pack(side="right")

    def _build_import(self) -> None:
        self.import_tab = ttk.Frame(self.tabs, padding=16)
        self.tabs.add(self.import_tab)
        self.file_button = ttk.Button(
            self.import_tab, textvariable=self._caption(("Elegir archivo…", "Choose file…")),
            command=self._select_file,
        )
        self.file_button.pack(anchor="w")
        ttk.Label(self.import_tab, textvariable=self.file_info, wraplength=540).pack(
            anchor="w", pady=(4, 12)
        )
        ttk.Label(
            self.import_tab, textvariable=self._caption(("Materia", "Subject")),
        ).pack(anchor="w")
        self.import_entry = ttk.Entry(self.import_tab, textvariable=self.import_subject)
        self.import_entry.pack(fill="x", pady=(4, 12))
        self.analyze_button = ttk.Button(
            self.import_tab, textvariable=self._caption(("Analizar archivo", "Analyze file")),
            command=self._analyze_import,
        )
        self.analyze_button.pack(anchor="e")

    def _build_results(self) -> None:
        self.results_tab = ttk.Frame(self.tabs, padding=16)
        self.tabs.add(self.results_tab, state="disabled")
        actions = ttk.Frame(self.results_tab)
        actions.pack(fill="x", pady=(0, 8))
        self.artifact_buttons = {}
        for key, caption in (
            ("pdf_file", ("Abrir PDF", "Open PDF")),
            ("output_dir", ("Abrir carpeta", "Open folder")),
            ("tts_audio_file", ("Reproducir audio", "Play audio")),
        ):
            button = ttk.Button(
                actions, textvariable=self._caption(caption),
                command=lambda key=key: self._open_artifact(key),
            )
            button.pack(side="left", padx=(0, 6))
            self.artifact_buttons[key] = button
        ttk.Button(
            actions, textvariable=self._caption(("Nueva sesión", "New session")),
            command=self._reset,
        ).pack(side="right")

        self.previews = ttk.Notebook(self.results_tab)
        self.previews.pack(fill="both", expand=True)
        self.previews.enable_traversal()
        self.markdown = ScrolledText(self.previews, wrap="word", state="disabled")
        self.summary = ScrolledText(self.previews, wrap="word", state="disabled")
        self.previews.add(self.markdown)
        self.previews.add(self.summary)
        self._update_language()

    def _update_language(self, _event: tk.Event | None = None) -> None:
        for variable, text in self.caption_updates:
            variable.set(self._translate(text))
        self.tabs.tab(self.record_tab, text=self._translate(("Grabar", "Record")))
        self.tabs.tab(self.import_tab, text=self._translate(("Importar", "Import")))
        self.tabs.tab(self.results_tab, text=self._translate(("Resultados", "Results")))
        self.previews.tab(0, text=self._translate(("Guía Markdown", "Markdown guide")))
        self.previews.tab(1, text=self._translate(("Resumen narrado", "Narrated summary")))
        self.sources.configure(text=self._translate(("Fuente de audio", "Audio source")))
        self._set_status(self.status_caption)
        self._refresh_controls()

    def _set_status(self, text: Caption) -> None:
        self.status_caption = text
        self.status.set(self._translate(text))

    def _refresh_controls(self) -> None:
        busy = self.job is not None
        recording = self.recording is not None
        self.provider_box.configure(state="disabled" if busy else "readonly")
        model_ready = not busy and bool(self.model.get())
        self.model_box.configure(state="readonly" if model_ready else "disabled")
        self.validate_button.state(["!disabled" if not busy and self.has_key else "disabled"])
        for widget in (self.record_entry, *self.source_buttons):
            widget.state(["disabled" if busy or recording else "!disabled"])
        for widget in (self.record_button, self.file_button, self.import_entry):
            widget.state(["disabled" if busy else "!disabled"])
        can_analyze = not busy and self.selected_file is not None
        self.analyze_button.state(["!disabled" if can_analyze else "disabled"])
        caption = ("Detener y analizar", "Stop and analyze") if recording else (
            "Iniciar grabación", "Start recording"
        )
        self.record_button.configure(text=self._translate(caption))
        for key, button in self.artifact_buttons.items():
            button.state(["!disabled" if self.artifacts.get(key) else "disabled"])

    def _submit(
        self, operation: Callable[..., Any], done: Callable[[Any], None],
        status: Caption, *args: Any,
    ) -> None:
        self.job = self.worker.submit(operation, *args)
        self._set_status(status)
        self._refresh_controls()
        self.progress.start()
        self.root.after(60, self._poll_job, done)

    def _poll_job(self, done: Callable[[Any], None]) -> None:
        job = self.job
        if job is None:
            return
        if not job.done():
            self.root.after(60, self._poll_job, done)
            return
        self.job = None
        self.progress.stop()
        self._set_status(("Grabando", "Recording") if self.recording else ("Listo", "Ready"))
        self._refresh_controls()
        try:
            result = job.result()
        except Exception as error:
            messagebox.showerror("ClassAnalizer", str(error), parent=self.root)
        else:
            done(result)

    def _close(self) -> None:
        if self.job is not None:
            messagebox.showinfo(
                "ClassAnalizer",
                self._translate(("Hay una operación en curso.", "An operation is in progress.")),
                parent=self.root,
            )
            return
        self.worker.shutdown(wait=False)
        self.root.destroy()

    def _load_initial_state(self, state: dict[str, Any]) -> None:
        self._apply_provider(state)
        if state["active_session"]:
            self._set_recording(state["active_session"])

    def _load_provider(self, _event: tk.Event) -> None:
        self.model.set("")
        self._submit(
            self.api.get_provider_state, self._apply_provider,
            ("Cargando modelos…", "Loading models…"), PROVIDERS[self.provider.get()],
        )

    def _apply_provider(self, state: dict[str, Any]) -> None:
        self.provider.set(next(label for label, key in PROVIDERS.items() if key == state["provider"]))
        self.has_key = state["has_api_key"]
        self._set_models(state["available_models"], state["model"])
        if not self.has_key:
            variable = f"{state['provider'].upper()}_API_KEY"
            self._set_status((f"Configura {variable} en .env", f"Set {variable} in .env"))

    def _set_models(self, models: list[dict[str, Any]], selected: str) -> None:
        ids = [model["id"] for model in models]
        self.model_box.configure(values=ids)
        self.model.set(selected if selected in ids else next(iter(ids), ""))
        self._refresh_controls()

    def _validate_key(self) -> None:
        self._submit(
            self.api.validate_api_key, self._show_validation,
            ("Validando clave…", "Validating key…"), PROVIDERS[self.provider.get()],
        )

    def _show_validation(self, result: dict[str, Any]) -> None:
        if result["is_valid"]:
            self._set_models(result["models"], self.model.get())
            self._set_status(("Clave válida", "Valid key"))
        else:
            self._set_status(("No se pudo validar la clave", "Could not validate the key"))

    def _set_recording(self, session: dict[str, Any] | None) -> None:
        self.recording = session
        if session:
            self.record_subject.set(session["subject"])
            self.source.set(session.get("source", "both"))
            self._set_status(("Grabando", "Recording"))
        self._refresh_controls()

    def _update_timer(self) -> None:
        seconds = 0
        if self.recording is not None:
            started = self.recording.get("start_timestamp", time.time())
            seconds = max(0, int(time.time() - started))
        hours, rest = divmod(seconds, 3600)
        minutes, seconds = divmod(rest, 60)
        self.timer.set(f"{hours:02d}:{minutes:02d}:{seconds:02d}")
        self.root.after(1000, self._update_timer)

    def _toggle_recording(self) -> None:
        if self.recording:
            self._submit(self.api.stop_recording_and_process, self._analyze_recording, (
                "Deteniendo grabación…", "Stopping recording…"
            ))
            return
        subject = self.record_subject.get().strip() or self._translate(("Clase", "Class"))
        self._submit(
            self.api.start_recording, self._start_result,
            ("Iniciando grabación…", "Starting recording…"), subject, self.source.get(),
        )

    def _start_result(self, result: dict[str, Any]) -> None:
        if self._succeeded(result):
            self._set_recording(result["session"])

    def _analyze_recording(self, result: dict[str, Any]) -> None:
        if self._succeeded(result):
            self._set_recording(None)
            session = result["session"]
            self._analyze(session["audio_file"], session["subject"])

    def _select_file(self) -> None:
        path = filedialog.askopenfilename(
            parent=self.root,
            filetypes=[
                (self._translate(("Audio y video", "Audio and video")), MEDIA_FILES),
                (self._translate(("Todos los archivos", "All files")), "*"),
            ],
        )
        if path:
            self.selected_file = Path(path)
            self.file_info.set(self.selected_file.name)
            if not self.import_subject.get():
                stem = self.selected_file.stem.replace("_", " ").replace("-", " ")
                self.import_subject.set(stem.title())
            self._refresh_controls()

    def _analyze_import(self) -> None:
        if self.selected_file is not None:
            subject = self.import_subject.get().strip() or self._translate(("Clase", "Class"))
            self._analyze(str(self.selected_file), subject)

    def _analyze(self, path: str, subject: str) -> None:
        self._submit(
            self.api.run_analysis, self._show_results,
            ("Analizando grabación…", "Analyzing recording…"), path, subject,
            self.model.get() or None, PROVIDERS.get(self.provider.get()),
            self._translate(("es", "en")),
        )

    def _succeeded(self, result: dict[str, Any]) -> bool:
        if result["status"] == "success":
            return True
        messagebox.showerror("ClassAnalizer", result["message"], parent=self.root)
        return False

    def _show_results(self, result: dict[str, Any]) -> None:
        if not self._succeeded(result):
            return
        self.artifacts = result["artifacts"]
        for widget, key in ((self.markdown, "markdown_content"), (self.summary, "tts_text")):
            widget.configure(state="normal")
            widget.delete("1.0", "end")
            widget.insert("1.0", self.artifacts[key])
            widget.configure(state="disabled")
        self.tabs.tab(self.results_tab, state="normal")
        self.tabs.select(self.results_tab)
        self.previews.select(0)
        if self.artifacts["tts_audio_file"]:
            self._set_status(("Guía generada", "Study guide generated"))
        else:
            self._set_status((
                "Guía generada. Audio no disponible.", "Study guide generated. Audio unavailable."
            ))
        self._refresh_controls()

    def _open_artifact(self, key: str) -> None:
        if path := self.artifacts.get(key):
            self._succeeded(self.api.open_path_in_system(path))

    def _reset(self) -> None:
        self.artifacts.clear()
        self.selected_file = None
        self.file_info.set("")
        self.import_subject.set("")
        self.tabs.select(self.record_tab)
        self.tabs.tab(self.results_tab, state="disabled")
        if self.job is None:
            self._set_status(("Grabando", "Recording") if self.recording else ("Listo", "Ready"))
        self._refresh_controls()
