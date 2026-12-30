import tkinter as tk
from tkinter import filedialog, font as tkfont, messagebox
import os
import time
from typing import Any, Callable, Dict, List, Optional

class NoteWindow(tk.Toplevel):
    """Representa una ventana de nota adhesiva independiente, sin bordes de SO, con barra de título personalizada."""
    
    # Paleta de colores premium (Post-it moderno)
    COLOR_PALETTE: Dict[str, Dict[str, str]] = {
        "yellow": {"bg": "#FFF9C4", "text": "#3E2723", "accent": "#FBC02D", "header": "#FFF59D"},
        "blue": {"bg": "#E3F2FD", "text": "#0D47A1", "accent": "#90CAF9", "header": "#BBDEFB"},
        "green": {"bg": "#E8F5E9", "text": "#1B5E20", "accent": "#A5D6A7", "header": "#C8E6C9"},
        "pink": {"bg": "#FCE4EC", "text": "#880E4F", "accent": "#F48FB1", "header": "#F8BBD0"},
        "purple": {"bg": "#F3E5F5", "text": "#4A148C", "accent": "#CE93D8", "header": "#E1BEE7"},
        "orange": {"bg": "#FFF3E0", "text": "#E65100", "accent": "#FFCC80", "header": "#FFE0B2"}
    }

    # Bordes en pixeles para redimensionar la ventana desde los extremos
    BORDER_LIMIT: int = 8

    def __init__(
        self,
        note_id: int,
        data: Dict[str, Any],
        on_change_callback: Callable[[], None],
        on_duplicate_callback: Callable[[Dict[str, Any]], None],
        on_delete_callback: Callable[[int, bool], None],
        on_new_callback: Callable[[], None],
        on_exit_callback: Callable[[], None],
        on_restore_callback: Optional[Callable[[int], None]] = None,
        get_archived_callback: Optional[Callable[[], List[Dict[str, Any]]]] = None,
        on_open_manager_callback: Optional[Callable[[], None]] = None,
        font_family: str = "Segoe UI",
        font_size: int = 10
    ) -> None:
        super().__init__()
        
        self.note_id = note_id
        self.on_change_callback = on_change_callback
        self.on_duplicate_callback = on_duplicate_callback
        self.on_delete_callback = on_delete_callback
        self.on_new_callback = on_new_callback
        self.on_exit_callback = on_exit_callback
        self.on_restore_callback = on_restore_callback
        self.get_archived_callback = get_archived_callback
        self.on_open_manager_callback = on_open_manager_callback
        
        # Extraer estado o aplicar predeterminados
        self.title = data.get("title", f"Nota #{self.note_id}")
        self.archived = data.get("archived", False)
        self.x = data.get("x", 100)
        self.y = data.get("y", 100)
        self.width = data.get("width", 300)
        self.height = data.get("height", 250)
        self.color_name = data.get("color", "yellow")
        if self.color_name not in self.COLOR_PALETTE:
            self.color_name = "yellow"
        self.alpha = data.get("alpha", 0.95)
        self.topmost = data.get("topmost", True)
        self.initial_text = data.get("text", "")
        self.bg_image_path: str = data.get("bg_image", "")
        self._bg_photo: Optional[Any] = None
        
        # Estado de maximización
        self.is_maximized = False
        self.normal_geometry = f"{self.width}x{self.height}+{self.x}+{self.y}"
        
        # Programación del timer para retrasar el guardado (debouncing)
        self.save_timer_id: Optional[str] = None
        
        # Configurar propiedades de la ventana de Tkinter
        self.wm_title(self.title)
        self.overrideredirect(True)  # Elimina barra de título del sistema operativo
        self.attributes("-alpha", self.alpha)
        self.attributes("-topmost", self.topmost)
        self.geometry(f"{self.width}x{self.height}+{self.x}+{self.y}")
        self.after(100, self._set_appwindow)
        
        # Estilos y Fuentes
        self.font_family = font_family
        self.font_size = font_size
        self.custom_font = tkfont.Font(family=self.font_family, size=self.font_size)
        
        # Construir Interfaz Gráfica
        self._setup_ui()
        
        # Eventos para redimensionamiento manual por los bordes
        self.bind("<Motion>", self._on_mouse_motion)
        self.bind("<ButtonPress-1>", self._on_left_press)
        self.bind("<ButtonRelease-1>", self._on_left_release)
        self.bind("<B1-Motion>", self._on_resize_drag)
        
        # Atajos de Teclado
        self.bind("<Control-n>", lambda e: self.on_new_callback())
        self.bind("<Control-d>", lambda e: self._duplicate_note())
        self.bind("<Control-w>", lambda e: self.on_delete_callback(self.note_id))
        self.bind("<Control-s>", lambda e: self._manual_save())
        self.bind("<Escape>", lambda e: self._close_context_menu())
        
        # Forzar foco inicial en el editor
        self.editor.focus_set()

    def _setup_ui(self) -> None:
        """Crea y organiza los widgets en la interfaz de la nota adhesiva."""
        color_scheme = self.COLOR_PALETTE[self.color_name]
        
        # Contenedor Principal (Simula un borde suave)
        self.main_container = tk.Frame(self, bg=color_scheme["bg"], bd=1, highlightthickness=0)
        self.main_container.pack(fill=tk.BOTH, expand=True)

        # Fondo de imagen opcional (detrás de los widgets, visible en márgenes/bordes)
        self.bg_label = tk.Label(self.main_container, bd=0, highlightthickness=0)
        
        # =====================================================================
        # BARRA DE TÍTULO PERSONALIZADA
        # =====================================================================
        self.title_bar = tk.Frame(self.main_container, bg=color_scheme["header"], height=30)
        self.title_bar.pack(fill=tk.X, side=tk.TOP)
        self.title_bar.pack_propagate(False)
        
        # Eventos de arrastre restringidos únicamente a la barra de título
        self.title_bar.bind("<ButtonPress-1>", self._on_title_press)
        self.title_bar.bind("<B1-Motion>", self._on_title_drag)
        self.title_bar.bind("<Double-Button-1>", lambda e: self._toggle_maximize())
        
        # Título / Etiqueta identificativa de la Nota (doble clic para renombrar)
        self.title_label = tk.Label(
            self.title_bar,
            text=self.title,
            font=(self.font_family, int(self.font_size * 0.9), "bold"),
            bg=color_scheme["header"],
            fg=color_scheme["text"]
        )
        self.title_label.pack(side=tk.LEFT, padx=8)
        self.title_label.bind("<ButtonPress-1>", self._on_title_press)
        self.title_label.bind("<B1-Motion>", self._on_title_drag)
        self.title_label.bind("<Double-Button-1>", lambda e: self._start_rename_title())
        
        # --- Botones de control (Derecha) ---
        # Botón de Cerrar (X)
        self.btn_close = tk.Button(
            self.title_bar,
            text="✕",
            font=(self.font_family, int(self.font_size * 0.9)),
            bg=color_scheme["header"],
            fg=color_scheme["text"],
            bd=0,
            highlightthickness=0,
            activebackground="#E57373",
            activeforeground="white",
            padx=8,
            command=lambda: self.on_delete_callback(self.note_id)
        )
        self.btn_close.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Botón de Maximizar (🗖)
        self.btn_maximize = tk.Button(
            self.title_bar,
            text="🗖",
            font=(self.font_family, int(self.font_size * 0.8)),
            bg=color_scheme["header"],
            fg=color_scheme["text"],
            bd=0,
            highlightthickness=0,
            activebackground=color_scheme["bg"],
            activeforeground=color_scheme["text"],
            padx=8,
            command=self._toggle_maximize
        )
        self.btn_maximize.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Botón de Minimizar (🗕)
        self.btn_minimize = tk.Button(
            self.title_bar,
            text="🗕",
            font=(self.font_family, int(self.font_size * 0.8)),
            bg=color_scheme["header"],
            fg=color_scheme["text"],
            bd=0,
            highlightthickness=0,
            activebackground=color_scheme["bg"],
            activeforeground=color_scheme["text"],
            padx=8,
            command=self._minimize_window
        )
        self.btn_minimize.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Botón de Always on Top (Pin / Tilde interactivo)
        always_on_top_text = "📌 [✓]" if self.topmost else "📌 [  ]"
        self.btn_always_on_top = tk.Button(
            self.title_bar,
            text=always_on_top_text,
            font=(self.font_family, int(self.font_size * 0.8)),
            bg=color_scheme["header"],
            fg=color_scheme["text"],
            bd=0,
            highlightthickness=0,
            activebackground=color_scheme["bg"],
            activeforeground=color_scheme["text"],
            padx=6,
            command=self._toggle_always_on_top_button
        )
        self.btn_always_on_top.pack(side=tk.RIGHT, fill=tk.Y)

        # Botón de Guardar manual
        self.btn_save = tk.Button(
            self.title_bar,
            text="💾",
            font=(self.font_family, int(self.font_size * 0.85)),
            bg=color_scheme["header"],
            fg=color_scheme["text"],
            bd=0,
            highlightthickness=0,
            activebackground=color_scheme["bg"],
            activeforeground=color_scheme["text"],
            padx=6,
            command=self._manual_save
        )
        self.btn_save.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Area del Editor de Texto
        self.editor = tk.Text(
            self.main_container,
            font=self.custom_font,
            bg=color_scheme["bg"],
            fg=color_scheme["text"],
            insertbackground=color_scheme["text"],
            bd=0,
            highlightthickness=0,
            padx=12,
            pady=8,
            undo=True,
            maxundo=100
        )
        self.editor.pack(fill=tk.BOTH, expand=True, padx=10, pady=(4, 4))
        self.editor.insert(tk.END, self.initial_text)
        
        # Eventos para detectar cambios en el editor y programar auto-guardado
        self.editor.bind("<<Modified>>", self._on_text_modified)
        
        # Barra Inferior Opcional para Fecha/Hora
        self.footer_frame = tk.Frame(self.main_container, bg=color_scheme["bg"])
        self.footer_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=12, pady=4)
        
        self.lbl_datetime = tk.Label(
            self.footer_frame,
            text="",
            font=(self.font_family, int(self.font_size * 0.8)),
            bg=color_scheme["bg"],
            fg=color_scheme["accent"]
        )
        self.lbl_datetime.pack(side=tk.RIGHT)
        
        self._update_datetime()
        
        # Menú contextual
        self.context_menu = tk.Menu(self, tearoff=0)
        self.editor.bind("<Button-3>", self._show_context_menu)
        self.title_bar.bind("<Button-3>", self._show_context_menu)

        # Aplicar imagen de fondo guardada si existe
        if self.bg_image_path:
            self._apply_bg_image(self.bg_image_path)

    def _update_datetime(self) -> None:
        """Actualiza la fecha y hora en el footer si está configurado."""
        current_time = time.strftime("%d/%m/%Y %H:%M")
        self.lbl_datetime.config(text=current_time)
        self.after(60000, self._update_datetime)

    def get_data(self) -> Dict[str, Any]:
        """Devuelve un diccionario representativo con el estado actual de la nota."""
        # Si está maximizada, obtener la geometría original de antes de maximizar
        if self.is_maximized:
            geom = self.normal_geometry.split("+")
        else:
            geom = self.geometry().split("+")
            
        size = geom[0].split("x")
        width = int(size[0])
        height = int(size[1])
        x = int(geom[1])
        y = int(geom[2])
        
        text = self.editor.get("1.0", tk.END)
        if text.endswith("\n"):
            text = text[:-1]
            
        # Actualizar variables de clase con la geometría real
        self.width = width
        self.height = height
        self.x = x
        self.y = y

        return {
            "id": self.note_id,
            "title": self.title,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "color": self.color_name,
            "alpha": self.alpha,
            "topmost": self.topmost,
            "text": text,
            "archived": self.archived,
            "bg_image": self.bg_image_path
        }

    # =========================================================================
    # EVENTOS DE ARRASTRE EXCLUSIVOS A LA BARRA DE TÍTULO
    # =========================================================================
    
    def _on_title_press(self, event: tk.Event) -> None:
        """Detecta el inicio del arrastre de la ventana desde la barra de título."""
        self.drag_start_x = event.x_root
        self.drag_start_y = event.y_root
        self.drag_orig_x = self.winfo_x()
        self.drag_orig_y = self.winfo_y()

    def _on_title_drag(self, event: tk.Event) -> None:
        """Mueve la ventana en respuesta al arrastre en la barra de título."""
        if self.is_maximized:
            return  # Evitar mover si está maximizada
        dx = event.x_root - self.drag_start_x
        dy = event.y_root - self.drag_start_y
        self.geometry(f"+{self.drag_orig_x + dx}+{self.drag_orig_y + dy}")
        self._trigger_autosave()

    # =========================================================================
    # REDIMENSIONAMIENTO DESDE LOS BORDES
    # =========================================================================

    def _on_left_press(self, event: tk.Event) -> None:
        """Determina si se inicia una redimensión en los bordes de la ventana."""
        self.resize_mode = self._get_resize_mode(event.x, event.y)
        if self.resize_mode != "move":
            self.start_x = event.x_root
            self.start_y = event.y_root
            self.orig_geom = self.geometry()
            self.editor.config(state=tk.DISABLED)

    def _on_left_release(self, event: tk.Event) -> None:
        """Libera la bandera de redimensionamiento."""
        self.resize_mode = None
        self.editor.config(state=tk.NORMAL)
        self._trigger_autosave()

    def _get_resize_mode(self, x: int, y: int) -> str:
        """Determina qué borde o esquina se está señalando."""
        w = self.winfo_width()
        h = self.winfo_height()
        
        left = x < self.BORDER_LIMIT
        right = x > w - self.BORDER_LIMIT
        top = y < self.BORDER_LIMIT
        bottom = y > h - self.BORDER_LIMIT
        
        if top and left: return "nw"
        if top and right: return "ne"
        if bottom and left: return "sw"
        if bottom and right: return "se"
        if top: return "n"
        if bottom: return "s"
        if left: return "w"
        if right: return "e"
        
        return "move"

    def _on_mouse_motion(self, event: tk.Event) -> None:
        """Actualiza el cursor visual según los límites de la ventana."""
        if self.is_maximized:
            self.config(cursor="")
            return
            
        mode = self._get_resize_mode(event.x, event.y)
        if mode == "nw" or mode == "se":
            self.config(cursor="size_nw_se")
        elif mode == "ne" or mode == "sw":
            self.config(cursor="size_ne_sw")
        elif mode == "n" or mode == "s":
            self.config(cursor="size_ns")
        elif mode == "w" or mode == "e":
            self.config(cursor="size_we")
        else:
            self.config(cursor="")

    def _on_resize_drag(self, event: tk.Event) -> None:
        """Modifica el tamaño de la ventana al arrastrar desde los bordes."""
        if not hasattr(self, 'resize_mode') or not self.resize_mode or self.resize_mode == "move" or self.is_maximized:
            return
            
        dx = event.x_root - self.start_x
        dy = event.y_root - self.start_y
        
        geom = self.orig_geom.split("+")
        size = geom[0].split("x")
        w = int(size[0])
        h = int(size[1])
        x = int(geom[1])
        y = int(geom[2])
        
        min_w, min_h = 180, 150
        new_w, new_h = w, h
        new_x, new_y = x, y
        
        if "e" in self.resize_mode:
            new_w = max(min_w, w + dx)
        if "w" in self.resize_mode:
            proposed_w = w - dx
            if proposed_w >= min_w:
                new_w = proposed_w
                new_x = x + dx
        if "s" in self.resize_mode:
            new_h = max(min_h, h + dy)
        if "n" in self.resize_mode:
            proposed_h = h - dy
            if proposed_h >= min_h:
                new_h = proposed_h
                new_y = y + dy
                
        self.geometry(f"{new_w}x{new_h}+{new_x}+{new_y}")

    # =========================================================================
    # BOTONES DE CONTROL DE LA BARRA DE TÍTULO
    # =========================================================================

    def _minimize_window(self) -> None:
        """Minimiza de forma compatible una ventana con overrideredirect activado."""
        # Guardar geometría actual antes de minimizar (si no está maximizada)
        if not self.is_maximized:
            geom = self.geometry().split("+")
            size = geom[0].split("x")
            if int(size[0]) > 1 and int(size[1]) > 1:
                self.width = int(size[0])
                self.height = int(size[1])
                self.x = int(geom[1])
                self.y = int(geom[2])

        # Desactivar temporalmente overrideredirect para permitir al SO procesar el minimizado
        self.overrideredirect(False)
        self.update_idletasks()
        self.iconify()
        # Esperar brevemente antes de escuchar <Map> para evitar que se dispare al recrear la ventana
        self.after(100, lambda: self.bind("<Map>", self._on_window_restored))

    def _on_window_restored(self, event: tk.Event) -> None:
        """Restaura el estado borderless sin bordes nativos al recuperar la ventana."""
        if event.widget is not self or self.state() != "normal":
            return
        self.unbind("<Map>")
        self.overrideredirect(True)
        # Forzar que vuelva a recordar su posición y tamaño
        if self.is_maximized:
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
            self.geometry(f"{screen_w}x{screen_h}+0+0")
        else:
            self.geometry(f"{self.width}x{self.height}+{self.x}+{self.y}")
        self.attributes("-topmost", self.topmost)
        self.after(10, self._set_appwindow)

    def _set_appwindow(self) -> None:
        """Fuerza que la ventana sin bordes aparezca en la barra de tareas de Windows."""
        try:
            import ctypes
            self.update_idletasks()
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            if hwnd == 0:
                hwnd = self.winfo_id()
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            self.wm_withdraw()
            self.after(20, self.wm_deiconify)
        except Exception:
            pass


    def _toggle_maximize(self) -> None:
        """Alterna el estado maximizado / restaurado de la ventana adhesiva."""
        if self.is_maximized:
            # Restaurar tamaño y posición normal
            self.geometry(self.normal_geometry)
            self.btn_maximize.config(text="🗖")
            self.is_maximized = False
        else:
            # Guardar la geometría previa para poder restaurar
            self.normal_geometry = self.geometry()
            # Maximizar cubriendo el área de la pantalla
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
            self.geometry(f"{screen_w}x{screen_h}+0+0")
            self.btn_maximize.config(text="🗗")
            self.is_maximized = True
            
        self._trigger_autosave()

    def _toggle_always_on_top_button(self) -> None:
        """Alterna el estado Always-on-top mediante el botón de la barra."""
        self.topmost = not self.topmost
        self.attributes("-topmost", self.topmost)
        always_on_top_text = "📌 [✓]" if self.topmost else "📌 [  ]"
        self.btn_always_on_top.config(text=always_on_top_text)
        self._trigger_autosave()

    # =========================================================================
    # MENÚ CONTEXTUAL Y ACCIONES
    # =========================================================================
    
    def _show_context_menu(self, event: tk.Event) -> None:
        """Despliega el menú contextual."""
        self.context_menu.delete(0, tk.END)
        
        # Nueva nota
        self.context_menu.add_command(label="Nueva Nota  (Ctrl+N)", command=self.on_new_callback)
        # Renombrar título
        self.context_menu.add_command(label="Renombrar título", command=self._start_rename_title)
        # Duplicar
        self.context_menu.add_command(label="Duplicar  (Ctrl+D)", command=self._duplicate_note)
        # Cerrar (archiva para recuperar luego)
        self.context_menu.add_command(label="Cerrar y guardar  (Ctrl+W)", command=lambda: self.on_delete_callback(self.note_id, False))
        # Eliminar definitivamente
        self.context_menu.add_command(label="Eliminar definitivamente", command=lambda: self.on_delete_callback(self.note_id, True))

        # Submenú de Notas guardadas (Recuperar)
        if self.get_archived_callback and self.on_restore_callback:
            archived_menu = tk.Menu(self.context_menu, tearoff=0)
            archived_list = self.get_archived_callback()
            if not archived_list:
                archived_menu.add_command(label="(No hay notas guardadas)", state=tk.DISABLED)
            else:
                for item in archived_list:
                    n_id = item.get("id")
                    n_title = item.get("title", f"Nota #{n_id}")
                    archived_menu.add_command(
                        label=n_title,
                        command=lambda nid=n_id: self.on_restore_callback(nid)
                    )
            self.context_menu.add_cascade(label="Notas guardadas (Recuperar)", menu=archived_menu)

        if self.on_open_manager_callback:
            self.context_menu.add_command(label="Administrador de notas...", command=self.on_open_manager_callback)
        
        self.context_menu.add_separator()
        
        # Always On Top Check
        topmost_label = "Always On Top: [✓] Activo" if self.topmost else "Always On Top: [  ] Inactivo"
        self.context_menu.add_command(label=topmost_label, command=self._toggle_always_on_top_button)
        
        # Submenú de Colores
        color_menu = tk.Menu(self.context_menu, tearoff=0)
        for col in self.COLOR_PALETTE.keys():
            indicator = " ✓" if col == self.color_name else ""
            color_menu.add_command(
                label=f"{col.capitalize()}{indicator}",
                command=lambda c=col: self._change_color(c)
            )
        self.context_menu.add_cascade(label="Color", menu=color_menu)
        
        # Submenú de Transparencia (0% = sólido, 100% = muy transparente)
        alpha_menu = tk.Menu(self.context_menu, tearoff=0)
        transparencies = [
            (0, 1.0),
            (10, 0.90),
            (20, 0.80),
            (30, 0.70),
            (50, 0.50),
            (70, 0.30),
            (100, 0.10),
        ]
        for percent, a in transparencies:
            indicator = " ✓" if abs(a - self.alpha) < 0.03 else ""
            alpha_menu.add_command(
                label=f"{percent}%{indicator}",
                command=lambda val=a: self._change_alpha(val)
            )
        self.context_menu.add_cascade(label="Transparencia", menu=alpha_menu)

        # Submenú de Imagen de fondo
        bg_menu = tk.Menu(self.context_menu, tearoff=0)
        bg_menu.add_command(label="Seleccionar imagen...", command=self._select_bg_image)
        if self.bg_image_path:
            bg_menu.add_command(label="Quitar imagen", command=self._clear_bg_image)
        self.context_menu.add_cascade(label="Imagen de fondo", menu=bg_menu)
        
        self.context_menu.add_separator()
        
        # Salir de toda la aplicación
        self.context_menu.add_command(label="Salir de la aplicación", command=self.on_exit_callback)
        
        # Desplegar
        self.context_menu.post(event.x_root, event.y_root)

    def _close_context_menu(self) -> None:
        """Cierra el menú contextual si está visible."""
        try:
            self.context_menu.unpost()
        except tk.TclError:
            pass

    def _change_color(self, color_name: str) -> None:
        """Cambia el esquema de color de la nota adhesiva."""
        self.color_name = color_name
        color_scheme = self.COLOR_PALETTE[color_name]
        
        # Aplicar colores a los widgets
        self.main_container.config(bg=color_scheme["bg"])
        self.title_bar.config(bg=color_scheme["header"])
        self.title_label.config(bg=color_scheme["header"], fg=color_scheme["text"])
        self.btn_close.config(bg=color_scheme["header"], fg=color_scheme["text"])
        self.btn_maximize.config(bg=color_scheme["header"], fg=color_scheme["text"])
        self.btn_minimize.config(bg=color_scheme["header"], fg=color_scheme["text"])
        self.btn_always_on_top.config(bg=color_scheme["header"], fg=color_scheme["text"])
        self.btn_save.config(bg=color_scheme["header"], fg=color_scheme["text"])
        
        self.editor.config(bg=color_scheme["bg"], fg=color_scheme["text"], insertbackground=color_scheme["text"])
        self.footer_frame.config(bg=color_scheme["bg"])
        self.lbl_datetime.config(bg=color_scheme["bg"], fg=color_scheme["accent"])
        
        self._trigger_autosave()

    def _change_alpha(self, alpha_value: float) -> None:
        """Cambia la opacidad de la nota adhesiva."""
        self.alpha = alpha_value
        self.attributes("-alpha", alpha_value)
        self._trigger_autosave()

    def _select_bg_image(self) -> None:
        """Abre un selector de archivos para elegir una imagen de fondo."""
        filepath = filedialog.askopenfilename(
            parent=self,
            title="Seleccionar imagen de fondo",
            filetypes=[
                ("Imágenes", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                ("PNG / GIF", "*.png *.gif"),
                ("Todos los archivos", "*.*")
            ]
        )
        if filepath:
            self._apply_bg_image(filepath)
            self._trigger_autosave()

    def _clear_bg_image(self) -> None:
        """Quita la imagen de fondo actual y restaura el color sólido."""
        self.bg_image_path = ""
        self._bg_photo = None
        self.bg_label.place_forget()
        self.bg_label.config(image="")
        self.editor.pack_configure(padx=10, pady=(4, 4))
        self._trigger_autosave()

    def _apply_bg_image(self, filepath: str) -> None:
        """Carga y muestra la imagen de fondo en el contenedor principal."""
        if not filepath or not os.path.exists(filepath):
            self.bg_image_path = ""
            return
        try:
            try:
                from PIL import Image, ImageTk
                img = Image.open(filepath)
                w = max(self.winfo_width(), self.width, 300)
                h = max(self.winfo_height(), self.height, 250)
                img = img.resize((w, h), Image.Resampling.LANCZOS)
                self._bg_photo = ImageTk.PhotoImage(img)
            except ImportError:
                ext = os.path.splitext(filepath)[1].lower()
                if ext not in (".png", ".gif"):
                    messagebox.showwarning(
                        "Formato no soportado",
                        "Para usar imágenes JPG/BMP/WEBP instala Pillow (pip install pillow) o selecciona una imagen PNG/GIF.",
                        parent=self
                    )
                    self.bg_image_path = ""
                    return
                self._bg_photo = tk.PhotoImage(file=filepath)

            self.bg_image_path = filepath
            self.bg_label.config(image=self._bg_photo)
            self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
            self.bg_label.lower()
            self.editor.pack_configure(padx=24, pady=14)
        except Exception as e:
            messagebox.showerror(
                "Error al cargar imagen",
                f"No se pudo cargar la imagen seleccionada:\n{e}",
                parent=self
            )
            self.bg_image_path = ""
            self._bg_photo = None

    def _start_rename_title(self) -> None:
        """Permite editar el título de la nota inline en la barra superior."""
        color_scheme = self.COLOR_PALETTE[self.color_name]
        self.title_label.pack_forget()
        entry = tk.Entry(
            self.title_bar,
            font=(self.font_family, int(self.font_size * 0.9), "bold"),
            bg=color_scheme["bg"],
            fg=color_scheme["text"],
            insertbackground=color_scheme["text"],
            bd=1,
            width=18
        )
        entry.insert(0, self.title)
        entry.select_range(0, tk.END)
        entry.pack(side=tk.LEFT, padx=8)
        entry.focus_set()

        def finish_rename(event: Optional[tk.Event] = None) -> None:
            new_title = entry.get().strip()
            if new_title:
                self.title = new_title
                self.wm_title(self.title)
                self.title_label.config(text=self.title)
                self._trigger_autosave()
            entry.destroy()
            self.title_label.pack(side=tk.LEFT, padx=8)

        entry.bind("<Return>", finish_rename)
        entry.bind("<FocusOut>", finish_rename)

    def _duplicate_note(self) -> None:
        """Crea una copia de la nota actual desplazada ligeramente en pantalla."""
        current_data = self.get_data()
        current_data["x"] += 30
        current_data["y"] += 30
        if "id" in current_data:
            del current_data["id"]
        self.on_duplicate_callback(current_data)

    # =========================================================================
    # LÓGICA DE DETECCIÓN Y RETARDO DE GUARDADO AUTOMÁTICO
    # =========================================================================
    
    def _on_text_modified(self, event: tk.Event) -> None:
        """Se activa al ingresar o modificar texto en el editor."""
        if self.editor.edit_modified():
            self._trigger_autosave()
            self.editor.edit_modified(False)

    def _trigger_autosave(self) -> None:
        """Programa un auto-guardado retrasado (debouncing)."""
        if self.save_timer_id is not None:
            self.after_cancel(self.save_timer_id)
        self.save_timer_id = self.after(300, self._execute_save)

    def _execute_save(self) -> None:
        """Ejecuta la llamada de retorno para consolidar el estado."""
        self.save_timer_id = None
        self.on_change_callback()

    def _manual_save(self) -> None:
        """Guarda inmediatamente la nota y muestra confirmación visual en el botón."""
        if self.save_timer_id is not None:
            self.after_cancel(self.save_timer_id)
            self.save_timer_id = None
        self.on_change_callback()
        self.btn_save.config(text="✓")
        self.after(1200, lambda: self.btn_save.config(text="💾") if self.winfo_exists() else None)
