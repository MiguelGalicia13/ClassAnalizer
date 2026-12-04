import time
import tkinter as tk
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import TYPE_CHECKING, Any

from classanalizer.gui import theme

if TYPE_CHECKING:
    from classanalizer.gui.app import DesktopBridgeApi

PROVIDERS = {
    "Google Gemini": "gemini",
    "Anthropic Claude": "anthropic",
    "OpenAI": "openai",
    "DeepSeek": "deepseek",
}
MEDIA_FILES = "*.mp3 *.wav *.m4a *.mp4 *.mkv *.webm *.ogg *.aac *.flac *.mov *.avi"
Caption = tuple[str, str]

READY = ("Listo", "Ready")
RECORDING = ("Grabando", "Recording")
ANALYZING = ("Analizando grabación…", "Analyzing recording…")
ERROR = ("Ocurrió un error", "An error occurred")
VALIDATION_CAPTIONS = {
    "neutral": ("Sin validar", "Not validated"),
    "processing": ("Validando…", "Validating…"),
    "success": ("Clave válida", "Valid key"),
    "error": ("Clave no validada", "Validation failed"),
}


class DesktopWindow:
    def __init__(self, root: tk.Tk, api: "DesktopBridgeApi") -> None:
        self.root = root
        self.api = api
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.job: Future[Any] | None = None
        self.caption_updates: list[tuple[tk.StringVar, Caption]] = []
        self.recording: dict[str, Any] | None = None
        self.artifacts: dict[str, Any] = {}
        self.has_key = False
        self.selected_file: Path | None = None
        self.language = tk.StringVar(root, "Español")
        self.provider = tk.StringVar(root)
        self.model = tk.StringVar(root)
        self.source = tk.StringVar(root, "meet")
        self.record_subject = tk.StringVar(root)
        self.import_subject = tk.StringVar(root)
        self.file_info = tk.StringVar(root)
        self.timer = tk.StringVar(root, "00:00:00")
        self.status = tk.StringVar(root)
        self.status_caption = READY
        self.status_tone = "neutral"
        self.validation_tone = "neutral"

        root.title("ClassAnalizer")
        root.geometry("1000x700")
        root.minsize(800, 550)
        root.protocol("WM_DELETE_WINDOW", self._close)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(2, weight=1)
        theme.apply(root)

        sidebar = ttk.Frame(root, style="Sidebar.TFrame", width=theme.SIDEBAR_WIDTH)
        sidebar.grid(row=0, column=0, rowspan=3, sticky="nsew")
        sidebar.grid_propagate(False)
        self._build_settings()
        ttk.Frame(root, style="Divider.TFrame", height=1).grid(row=1, column=1, sticky="ew")

        self.tabs = ttk.Notebook(root, style="Workspace.TNotebook", takefocus=False)
        self.tabs.grid(row=2, column=1, sticky="nsew")
        self.tabs.enable_traversal()
        self._build_recording()
        self._build_import()
        self._build_results()
        self._build_sidebar(sidebar)
        self._build_status_bar()

        self._update_language()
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

    def _build_sidebar(self, sidebar: ttk.Frame) -> None:
        sidebar.columnconfigure(0, weight=1)
        brand = ttk.Frame(sidebar, style="Sidebar.TFrame")
        brand.grid(sticky="ew", padx=theme.PANEL, pady=(theme.MARGIN, theme.MARGIN))
        mark = tk.Canvas(brand, width=28, height=28, background=theme.ACCENT, highlightthickness=0)
        mark.grid(row=0, column=0, padx=(0, theme.GAP))
        mark.create_line(5, 14, 9, 14, 11, 8, 15, 20, 18, 10, 20, 14, 23, 14,
                         width=2, fill=theme.BACKGROUND)
        ttk.Label(brand, text="ClassAnalizer", style="Brand.TLabel").grid(row=0, column=1)
        ttk.Label(
            sidebar, textvariable=self._caption(("ESPACIO DE TRABAJO", "WORKSPACE")),
            style="SidebarCaption.TLabel",
        ).grid(sticky="w", padx=theme.PANEL, pady=(0, theme.GAP))

        self.navigation = {}
        for page, caption in (
            (self.record_tab, ("●   Grabar", "●   Record")),
            (self.import_tab, ("↓   Importar", "↓   Import")),
            (self.results_tab, ("≡   Resultados", "≡   Results")),
        ):
            row = ttk.Frame(sidebar, style="Sidebar.TFrame")
            row.grid(sticky="ew", padx=theme.GAP, pady=(0, theme.SMALL))
            row.columnconfigure(1, weight=1)
            line = ttk.Frame(row, width=3, style="NavLine.TFrame")
            line.grid(row=0, column=0, sticky="ns")
            button = ttk.Button(
                row, textvariable=self._caption(caption), style="Navigation.TButton",
                command=lambda page=page: self.tabs.select(page),
            )
            button.grid(row=0, column=1, sticky="ew")
            self.navigation[page] = (button, line)
        self.tabs.bind("<<NotebookTabChanged>>", self._sync_navigation)

    def _sync_navigation(self, _event: tk.Event | None = None) -> None:
        active_page = self.tabs.select()
        for page, (button, line) in self.navigation.items():
            selected = str(page) == active_page
            disabled = self.tabs.tab(page, "state") == "disabled"
            button.state(["selected" if selected else "!selected", "disabled" if disabled else "!disabled"])
            line.configure(style="Selected.NavLine.TFrame" if selected else "NavLine.TFrame")

    def _build_settings(self) -> None:
        settings = ttk.Frame(self.root, style="Header.TFrame", padding=(theme.MARGIN, theme.PANEL))
        settings.grid(row=0, column=1, sticky="ew")
        settings.columnconfigure(1, weight=1)
        self.provider_box = ttk.Combobox(
            settings, textvariable=self.provider, values=tuple(PROVIDERS),
            state="readonly", width=14, style="App.TCombobox",
        )
        self.provider_box.bind("<<ComboboxSelected>>", self._load_provider)
        self.model_box = ttk.Combobox(
            settings, textvariable=self.model, state="readonly", width=1, style="App.TCombobox",
        )
        language = ttk.Combobox(
            settings, textvariable=self.language, values=("Español", "English"),
            state="readonly", width=8, style="App.TCombobox",
        )
        language.bind("<<ComboboxSelected>>", self._update_language)
        for column, (caption, widget) in enumerate((
            (("Proveedor", "Provider"), self.provider_box),
            (("Modelo", "Model"), self.model_box),
            (("Idioma", "Language"), language),
        )):
            ttk.Label(settings, textvariable=self._caption(caption), style="Header.TLabel").grid(
                row=0, column=column, sticky="w", pady=(0, theme.SMALL),
            )
            widget.grid(row=1, column=column, sticky="ew", padx=(0, theme.FIELD))

        self.validation_label = ttk.Label(settings, style="neutral.Header.TLabel")
        self.validation_label.grid(row=0, column=3, sticky="w", pady=(0, theme.SMALL))
        self.validate_button = ttk.Button(
            settings, textvariable=self._caption(("Validar clave", "Validate key")),
            command=self._validate_key, style="Secondary.TButton",
        )
        self.validate_button.grid(row=1, column=3, sticky="ew")

    def _build_status_bar(self) -> None:
        bar = ttk.Frame(self.root, style="Status.TFrame", padding=(theme.PANEL, theme.GAP))
        bar.grid(row=3, column=0, columnspan=2, sticky="ew")
        bar.columnconfigure(1, weight=1)
        self.status_dot = self._dot(bar, theme.SIDEBAR)
        self.status_dot.grid(row=0, column=0, padx=(0, theme.GAP))
        ttk.Label(bar, textvariable=self.status, style="Status.TLabel", width=1).grid(
            row=0, column=1, sticky="ew",
        )
        self.progress = ttk.Progressbar(
            bar, mode="indeterminate", length=144, style="Idle.App.Horizontal.TProgressbar",
        )
        self.progress.grid(row=0, column=2, padx=(theme.FIELD, 0))

    def _dot(self, parent: tk.Misc, surface: str) -> tk.Canvas:
        dot = tk.Canvas(parent, width=theme.GAP, height=theme.GAP, background=surface, highlightthickness=0)
        dot.create_oval(1, 1, theme.GAP - 1, theme.GAP - 1, fill=theme.MUTED, width=0, tags="dot")
        return dot

    def _heading(self, parent: ttk.Frame, title: Caption, subtitle: Caption | None = None) -> None:
        ttk.Label(parent, textvariable=self._caption(title), style="Title.TLabel").pack(anchor="w")
        if subtitle is not None:
            label = ttk.Label(
                parent, textvariable=self._caption(subtitle), style="Subtitle.TLabel", width=1,
            )
            label.pack(fill="x", pady=(theme.SMALL, 0))
            label.bind("<Configure>", lambda event: label.configure(wraplength=event.width))

    def _subject_field(self, parent: ttk.Frame, variable: tk.StringVar) -> ttk.Entry:
        ttk.Label(parent, textvariable=self._caption(("Materia", "Subject"))).pack(
            anchor="w", pady=(theme.MARGIN, theme.SMALL),
        )
        entry = ttk.Entry(parent, textvariable=variable, style="App.TEntry")
        entry.pack(fill="x")
        return entry

    def _build_recording(self) -> None:
        self.record_tab = ttk.Frame(self.tabs, style="App.TFrame")
        self.tabs.add(self.record_tab)
        self.record_tab.columnconfigure(0, weight=1)
        self.record_tab.columnconfigure(1, minsize=theme.SCROLLBAR_WIDTH)
        self.record_tab.rowconfigure(0, weight=1)
        self.record_canvas = tk.Canvas(
            self.record_tab, background=theme.BACKGROUND, highlightthickness=0,
            yscrollincrement=theme.MARGIN, width=1, height=1,
        )
        self.record_canvas.grid(row=0, column=0, sticky="nsew")
        self.record_scrollbar = ttk.Scrollbar(
            self.record_tab, command=self.record_canvas.yview, style="App.Vertical.TScrollbar",
        )
        self.record_scrollbar.grid(row=0, column=1, sticky="ns")
        self.record_canvas.configure(yscrollcommand=self._show_record_scrollbar)
        self.record_body = ttk.Frame(
            self.record_canvas, style="App.TFrame",
            padding=(theme.MARGIN, theme.MARGIN, theme.MARGIN - theme.SCROLLBAR_WIDTH, theme.MARGIN),
        )
        self.record_content = self.record_canvas.create_window(0, 0, anchor="nw", window=self.record_body)
        self.record_body.bind("<Configure>", self._update_record_scroll_region)
        self.record_canvas.bind("<Configure>", self._resize_record)
        self.root.bind("<FocusIn>", self._keep_record_focus_visible, add=True)
        self.root.bind("<MouseWheel>", self._scroll_record, add=True)
        if self.root.tk.call("tk", "windowingsystem") == "x11":
            self.root.bind("<Button-4>", self._scroll_record, add=True)
            self.root.bind("<Button-5>", self._scroll_record, add=True)

        self._heading(self.record_body, ("Nueva grabación", "New recording"), (
            "Configura la fuente de audio e inicia una sesión.",
            "Configure your audio source and start a session.",
        ))
        self.record_entry = self._subject_field(self.record_body, self.record_subject)

        self.record_panels = ttk.Frame(self.record_body, style="App.TFrame")
        self.record_panels.pack(fill="x", pady=(theme.MARGIN, 0))
        sources = ttk.Frame(self.record_panels, style="Card.TFrame", padding=theme.PANEL)
        sources.grid(row=0, column=0, sticky="nsew")
        ttk.Label(
            sources, textvariable=self._caption(("Fuente de audio", "Audio source")),
            style="Section.TLabel",
        ).pack(anchor="w", pady=(0, theme.FIELD))
        self.source_buttons = []
        for value, caption in (
            ("meet", ("Solo audio del sistema", "System audio only")),
            ("both", ("Sistema y micrófono", "System audio and microphone")),
            ("mic", ("Solo micrófono", "Microphone only")),
        ):
            button = ttk.Radiobutton(
                sources, textvariable=self._caption(caption), variable=self.source, value=value,
                style="Source.TRadiobutton",
            )
            button.pack(fill="x", pady=(0, theme.SMALL))
            self.source_buttons.append(button)

        self.recording_card = ttk.Frame(self.record_panels, style="Card.TFrame", padding=theme.PANEL)
        ttk.Label(
            self.recording_card, style="CardCaption.TLabel",
            textvariable=self._caption(("DURACIÓN DE LA GRABACIÓN", "RECORDING DURATION")),
        ).pack()
        ttk.Label(self.recording_card, textvariable=self.timer, style="Timer.TLabel").pack(
            pady=(theme.SMALL, theme.GAP),
        )
        badge = tk.Frame(self.recording_card, background=theme.CARD)
        badge.pack()
        self.recording_dot = self._dot(badge, theme.CARD)
        self.recording_dot.pack(side="left", padx=(0, theme.SMALL))
        self.recording_badge = ttk.Label(badge, style="neutral.CardText.TLabel")
        self.recording_badge.pack(side="left")
        self.record_button = ttk.Button(
            self.recording_card, command=self._toggle_recording, style="Primary.TButton", width=20,
        )
        self.record_button.pack(pady=(theme.FIELD, 0))
        self._layout_record_panels(wide=True)

    def _layout_record_panels(self, wide: bool) -> None:
        self.record_panels.columnconfigure(0, weight=1, uniform="record" if wide else "")
        self.record_panels.columnconfigure(1, minsize=theme.MARGIN if wide else 0)
        self.record_panels.columnconfigure(2, weight=int(wide), uniform="record" if wide else "")
        self.recording_card.grid(
            row=0 if wide else 1, column=2 if wide else 0,
            pady=(0 if wide else theme.MARGIN, 0), sticky="nsew",
        )

    def _resize_record(self, event: tk.Event) -> None:
        self.record_canvas.itemconfigure(self.record_content, width=event.width)
        self._layout_record_panels(wide=event.width >= 600)

    def _update_record_scroll_region(self, _event: tk.Event) -> None:
        self.record_canvas.configure(scrollregion=self.record_canvas.bbox(self.record_content))

    def _show_record_scrollbar(self, first: str, last: str) -> None:
        self.record_scrollbar.set(first, last)
        if float(last) - float(first) < 1:
            self.record_scrollbar.grid()
        else:
            self.record_scrollbar.grid_remove()

    def _scroll_record(self, event: tk.Event) -> str | None:
        canvas = self.record_canvas
        if str(event.widget).startswith(str(canvas)) and canvas.yview() != (0.0, 1.0):
            canvas.yview_scroll(-1 if event.num == 4 or (event.num != 5 and event.delta > 0) else 1, "units")
            return "break"
        return None

    def _keep_record_focus_visible(self, event: tk.Event) -> None:
        widget = event.widget
        if not str(widget).startswith(f"{self.record_body}."):
            return
        canvas = self.record_canvas
        top = canvas.canvasy(0)
        offset = widget.winfo_rooty() - canvas.winfo_rooty()
        overflow = offset + widget.winfo_height() - canvas.winfo_height()
        if offset < 0 or overflow > 0:
            delta = offset - theme.PANEL if offset < 0 else overflow + theme.PANEL
            canvas.yview_moveto((top + delta) / self.record_body.winfo_height())

    def _build_import(self) -> None:
        self.import_tab = ttk.Frame(self.tabs, padding=theme.MARGIN, style="App.TFrame")
        self.tabs.add(self.import_tab)
        self._heading(self.import_tab, ("Importar audio", "Import audio"), (
            "Selecciona un archivo de audio para analizarlo con el modelo de IA configurado.",
            "Select an audio file to analyze using your configured AI model.",
        ))

        card = ttk.Frame(self.import_tab, padding=theme.PANEL, style="Card.TFrame")
        card.pack(fill="x", pady=(theme.MARGIN, 0))
        card.columnconfigure(1, weight=1)
        ttk.Label(
            card, textvariable=self._caption(("Archivo de audio", "Audio file")), style="Section.TLabel",
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, theme.FIELD))
        self.file_button = ttk.Button(
            card, textvariable=self._caption(("Elegir archivo", "Choose file")),
            command=self._select_file, style="Secondary.TButton",
        )
        self.file_button.grid(row=1, column=0, sticky="nw", padx=(0, theme.FIELD))
        self.file_label = ttk.Label(
            card, textvariable=self.file_info, width=1, style="neutral.CardText.TLabel",
        )
        self.file_label.grid(row=1, column=1, sticky="ew")
        self.file_label.bind(
            "<Configure>", lambda event: self.file_label.configure(wraplength=event.width),
        )
        self.import_entry = self._subject_field(self.import_tab, self.import_subject)
        self.analyze_button = ttk.Button(
            self.import_tab, command=self._analyze_import, style="Primary.TButton",
        )
        self.analyze_button.pack(anchor="e", pady=(theme.MARGIN, 0))

    def _build_results(self) -> None:
        self.results_tab = ttk.Frame(self.tabs, padding=theme.MARGIN, style="App.TFrame")
        self.tabs.add(self.results_tab, state="disabled")
        self._heading(self.results_tab, ("Resultados", "Results"))
        actions = ttk.Frame(self.results_tab, style="App.TFrame")
        actions.pack(fill="x", pady=(theme.PANEL, theme.FIELD))
        self.artifact_buttons = {}
        for key, caption in (
            ("pdf_file", ("Abrir PDF", "Open PDF")),
            ("output_dir", ("Abrir carpeta", "Open folder")),
            ("tts_audio_file", ("Reproducir audio", "Play audio")),
        ):
            button = ttk.Button(
                actions, textvariable=self._caption(caption), style="Secondary.TButton",
                command=lambda key=key: self._open_artifact(key),
            )
            button.pack(side="left", padx=(0, theme.GAP))
            self.artifact_buttons[key] = button
        ttk.Button(
            actions, textvariable=self._caption(("Nueva sesión", "New session")),
            command=self._reset, style="Secondary.TButton",
        ).pack(side="right")

        self.previews = ttk.Notebook(self.results_tab, style="Previews.TNotebook")
        self.previews.pack(fill="both", expand=True)
        self.previews.enable_traversal()
        self.markdown = self._build_preview()
        self.summary = self._build_preview()

    def _build_preview(self) -> tk.Text:
        page = ttk.Frame(self.previews, style="Card.TFrame")
        page.columnconfigure(0, weight=1)
        page.rowconfigure(0, weight=1)
        viewer = tk.Text(
            page, wrap="word", state="disabled", relief="flat", borderwidth=0,
            background=theme.CARD, foreground=theme.TEXT, selectbackground=theme.SELECTED,
            selectforeground=theme.TEXT, highlightbackground=theme.BORDER, highlightcolor=theme.ACCENT,
            highlightthickness=1, padx=theme.PANEL, pady=theme.PANEL, width=1, height=1,
        )
        scrollbar = ttk.Scrollbar(page, style="App.Vertical.TScrollbar", command=viewer.yview)
        viewer.configure(yscrollcommand=scrollbar.set)
        viewer.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.previews.add(page)
        return viewer

    def _update_language(self, _event: tk.Event | None = None) -> None:
        for variable, text in self.caption_updates:
            variable.set(self._translate(text))
        self.previews.tab(0, text=self._translate(("Guía Markdown", "Markdown guide")))
        self.previews.tab(1, text=self._translate(("Resumen narrado", "Narrated summary")))
        self._set_status(self.status_caption, self.status_tone)
        self._set_validation(self.validation_tone)
        self._refresh_controls()

    def _set_status(self, text: Caption, tone: str = "neutral") -> None:
        self.status_caption = text
        self.status_tone = tone
        self.status.set(self._translate(text))
        self.status_dot.itemconfigure("dot", fill=theme.STATUS_COLORS[tone])

    def _set_idle_status(self) -> None:
        if self.recording:
            self._set_status(RECORDING, "recording")
        else:
            self._set_status(READY)

    def _set_validation(self, tone: str) -> None:
        self.validation_tone = tone
        self.validation_label.configure(
            text=self._translate(VALIDATION_CAPTIONS[tone]), style=f"{tone}.Header.TLabel",
        )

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
        self.file_info.set(
            self.selected_file.name if self.selected_file else
            self._translate(("Ningún archivo seleccionado", "No file selected")),
        )
        self.file_label.configure(
            style="CardText.TLabel" if self.selected_file else "neutral.CardText.TLabel",
        )
        analysis_caption = ("Analizando…", "Analyzing…") if busy and self.status_caption == ANALYZING else (
            "Analizar archivo", "Analyze file"
        )
        self.analyze_button.configure(text=self._translate(analysis_caption))
        recording_tone = "recording" if recording else "neutral"
        self.recording_badge.configure(
            text=self._translate(RECORDING if recording else ("En espera", "Standby")),
            style=f"{recording_tone}.CardText.TLabel",
        )
        self.recording_dot.itemconfigure("dot", fill=theme.STATUS_COLORS[recording_tone])
        caption = ("Detener y analizar", "Stop and analyze") if recording else (
            "Iniciar grabación", "Start recording"
        )
        self.record_button.configure(
            text=self._translate(caption), style="Danger.TButton" if recording else "Primary.TButton",
        )
        for key, button in self.artifact_buttons.items():
            button.state(["!disabled" if self.artifacts.get(key) else "disabled"])
        self._sync_navigation()

    def _submit(
        self, operation: Callable[..., Any], done: Callable[[Any], None],
        status: Caption, *args: Any,
    ) -> None:
        self.job = self.worker.submit(operation, *args)
        self._set_status(status, "processing")
        self._refresh_controls()
        self.progress.configure(style="App.Horizontal.TProgressbar")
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
        self.progress.configure(style="Idle.App.Horizontal.TProgressbar")
        self._set_idle_status()
        self._refresh_controls()
        try:
            result = job.result()
        except Exception as error:
            if self.validation_tone == "processing":
                self._set_validation("error")
            self._set_status(ERROR, "error")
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
        self._set_validation("neutral")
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
            self._set_status((f"Configura {variable} en .env", f"Set {variable} in .env"), "warning")

    def _set_models(self, models: list[dict[str, Any]], selected: str) -> None:
        ids = [model["id"] for model in models]
        self.model_box.configure(values=ids)
        self.model.set(selected if selected in ids else next(iter(ids), ""))
        self._refresh_controls()

    def _validate_key(self) -> None:
        self._set_validation("processing")
        self._submit(
            self.api.validate_api_key, self._show_validation,
            ("Validando clave…", "Validating key…"), PROVIDERS[self.provider.get()],
        )

    def _show_validation(self, result: dict[str, Any]) -> None:
        if result["is_valid"]:
            self._set_validation("success")
            self._set_models(result["models"], self.model.get())
            self._set_status(VALIDATION_CAPTIONS["success"], "success")
        else:
            self._set_validation("error")
            self._set_status(("No se pudo validar la clave", "Could not validate the key"), "error")

    def _set_recording(self, session: dict[str, Any] | None) -> None:
        self.recording = session
        if session:
            self.record_subject.set(session["subject"])
            self.source.set(session.get("source", "both"))
            self._set_status(RECORDING, "recording")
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
            ANALYZING, path, subject,
            self.model.get() or None, PROVIDERS.get(self.provider.get()),
            self._translate(("es", "en")),
        )

    def _succeeded(self, result: dict[str, Any]) -> bool:
        if result["status"] == "success":
            return True
        self._set_status(ERROR, "error")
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
            self._set_status(("Guía generada", "Study guide generated"), "success")
        else:
            self._set_status((
                "Guía generada. Audio no disponible.", "Study guide generated. Audio unavailable."
            ), "warning")
        self._refresh_controls()

    def _open_artifact(self, key: str) -> None:
        if path := self.artifacts.get(key):
            self._succeeded(self.api.open_path_in_system(path))

    def _reset(self) -> None:
        self.artifacts.clear()
        self.selected_file = None
        self.import_subject.set("")
        self.tabs.select(self.record_tab)
        self.tabs.tab(self.results_tab, state="disabled")
        if self.job is None:
            self._set_idle_status()
        self._refresh_controls()
