import os
import time
import unicodedata
from typing import Any, Callable, Dict, List, Optional

from PySide6.QtCore import QEvent, QPoint, QRect, Qt, QTimer
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
    QPixmap,
    QShortcut,
    QTextCharFormat,
)
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QFileDialog,
    QFontComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from src.drawing_canvas import DrawingCanvas
from src.snake_game import SnakeGameWindow
from src.tetris_game import TetrisGameWindow


class NoteWindow(QWidget):
    """Ventana de nota adhesiva independiente en PySide6, sin bordes del SO y con barra de título personalizada."""

    COLOR_PALETTE: Dict[str, Dict[str, str]] = {
        "yellow": {"bg": "#FFF9C4", "text": "#3E2723", "accent": "#8D6E63", "header": "#FFF59D"},
        "blue": {"bg": "#E3F2FD", "text": "#0D47A1", "accent": "#1976D2", "header": "#BBDEFB"},
        "green": {"bg": "#E8F5E9", "text": "#1B5E20", "accent": "#388E3C", "header": "#C8E6C9"},
        "pink": {"bg": "#FCE4EC", "text": "#880E4F", "accent": "#C2185B", "header": "#F8BBD0"},
        "purple": {"bg": "#F3E5F5", "text": "#4A148C", "accent": "#7B1FA2", "header": "#E1BEE7"},
        "orange": {"bg": "#FFF3E0", "text": "#E65100", "accent": "#F57C00", "header": "#FFE0B2"},
    }

    TEXT_BG_OPTIONS: Dict[str, Optional[str]] = {
        "Transparente (sobre la foto)": None,
        "Blanco semitransparente": "rgba(255, 255, 255, 180)",
        "Oscuro semitransparente": "rgba(20, 20, 20, 170)",
        "Amarillo suave": "rgba(255, 249, 196, 210)",
        "Azul suave": "rgba(227, 242, 253, 210)",
        "Verde suave": "rgba(232, 245, 233, 210)",
    }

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
        font_size: int = 10,
        show_datetime: bool = True,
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

        self.note_title: str = data.get("title", f"Nota #{self.note_id}")
        self.archived: bool = data.get("archived", False)
        self.note_x: int = int(data.get("x", 100))
        self.note_y: int = int(data.get("y", 100))
        self.note_width: int = max(int(data.get("width", 300)), 180)
        self.note_height: int = max(int(data.get("height", 250)), 150)
        self.color_name: str = data.get("color", "yellow")
        if self.color_name not in self.COLOR_PALETTE:
            self.color_name = "yellow"
        self.alpha: float = float(data.get("alpha", 0.95))
        self.topmost: bool = bool(data.get("topmost", True))
        self.initial_text: str = data.get("text", "")
        self.initial_drawing: str = data.get("drawing", "")
        self.bg_image_path: str = data.get("bg_image", "")
        self.text_bg_color: Optional[str] = data.get("text_bg_color", None)
        self.show_datetime: bool = show_datetime

        self.font_family = font_family
        self.font_size = font_size

        self._bg_pixmap: Optional[QPixmap] = None
        self._drag_pos: Optional[QPoint] = None
        self._resize_mode: Optional[str] = None
        self._resize_start_pos: Optional[QPoint] = None
        self._resize_start_geom: Optional[QRect] = None
        self._active_menu: Optional[QMenu] = None

        # Timer de debouncing para auto-guardado
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(300)
        self._save_timer.timeout.connect(self._execute_save)

        # Configuración de ventana sin bordes pero presente en barra de tareas
        self._apply_window_flags()
        self.setWindowTitle(self.note_title)
        self.setGeometry(self.note_x, self.note_y, self.note_width, self.note_height)
        self.setMinimumSize(180, 150)
        self.setWindowOpacity(self.alpha)
        self.setMouseTracking(True)

        self._setup_ui()
        self._setup_shortcuts()
        self._load_bg_pixmap(self.bg_image_path)
        self._apply_styles()

        self.show()
        self.editor.setFocus()

    def _apply_window_flags(self) -> None:
        """Configura los flags de ventana sin bordes y Always-on-Top."""
        flags = Qt.Window | Qt.FramelessWindowHint
        if self.topmost:
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)

    def _setup_ui(self) -> None:
        """Construye la barra de título, el editor y el pie de fecha/hora."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Barra de título personalizada
        self.title_bar = QFrame(self)
        self.title_bar.setFixedHeight(30)
        self.title_bar.setMouseTracking(True)

        title_layout = QHBoxLayout(self.title_bar)
        title_layout.setContentsMargins(8, 0, 2, 0)
        title_layout.setSpacing(2)

        self.title_label = QLabel(self.note_title, self.title_bar)
        self.title_label.setFont(QFont(self.font_family, max(8, self.font_size - 1), QFont.Bold))
        self.title_bar.installEventFilter(self)
        self.title_label.installEventFilter(self)
        title_layout.addWidget(self.title_label)

        self.title_edit = QLineEdit(self.title_bar)
        self.title_edit.setFont(QFont(self.font_family, max(8, self.font_size - 1), QFont.Bold))
        self.title_edit.hide()
        self.title_edit.returnPressed.connect(self._finish_rename_title)
        self.title_edit.editingFinished.connect(self._finish_rename_title)
        title_layout.addWidget(self.title_edit)

        title_layout.addStretch()

        btn_font = QFont(self.font_family, max(8, self.font_size - 1))

        self.btn_game = QPushButton("🎮", self.title_bar)
        self.btn_game.setFont(btn_font)
        self.btn_game.setFixedSize(28, 28)
        self.btn_game.setToolTip("Minijuegos")
        self.btn_game.clicked.connect(self._show_games_menu)
        title_layout.addWidget(self.btn_game)

        self.btn_format = QPushButton("Aa", self.title_bar)
        self.btn_format.setFont(btn_font)
        self.btn_format.setCheckable(True)
        self.btn_format.setFixedSize(28, 28)
        self.btn_format.setToolTip("Mostrar/ocultar formato de texto")
        self.btn_format.clicked.connect(self._toggle_format_bar)
        title_layout.addWidget(self.btn_format)

        self.btn_save = QPushButton("💾", self.title_bar)
        self.btn_save.setFont(btn_font)
        self.btn_save.setFixedSize(28, 28)
        self.btn_save.clicked.connect(self._manual_save)
        title_layout.addWidget(self.btn_save)

        self.btn_always_on_top = QPushButton("📌 [✓]" if self.topmost else "📌 [  ]", self.title_bar)
        self.btn_always_on_top.setFont(btn_font)
        self.btn_always_on_top.setFixedHeight(28)
        self.btn_always_on_top.clicked.connect(self._toggle_always_on_top)
        title_layout.addWidget(self.btn_always_on_top)

        self.btn_minimize = QPushButton("🗕", self.title_bar)
        self.btn_minimize.setFont(btn_font)
        self.btn_minimize.setFixedSize(28, 28)
        self.btn_minimize.clicked.connect(self.showMinimized)
        title_layout.addWidget(self.btn_minimize)

        self.btn_maximize = QPushButton("🗖", self.title_bar)
        self.btn_maximize.setFont(btn_font)
        self.btn_maximize.setFixedSize(28, 28)
        self.btn_maximize.clicked.connect(self._toggle_maximize)
        title_layout.addWidget(self.btn_maximize)

        self.btn_close = QPushButton("✕", self.title_bar)
        self.btn_close.setFont(btn_font)
        self.btn_close.setFixedSize(28, 28)
        self.btn_close.clicked.connect(self._request_close)
        title_layout.addWidget(self.btn_close)

        main_layout.addWidget(self.title_bar)

        # Barra de formato de texto (desplegable, oculta por defecto)
        self.format_bar = QFrame(self)
        self.format_bar.setFixedHeight(40)
        self.format_bar.setStyleSheet("""
            QFrame {
                background-color: rgba(255, 255, 255, 0.82);
                border: 1px solid rgba(0, 0, 0, 0.10);
                border-radius: 8px;
                margin: 4px 6px 2px 6px;
            }
            QPushButton {
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 6px;
                color: #2C2C2C;
                padding: 2px;
            }
            QPushButton:hover {
                background-color: rgba(0, 0, 0, 0.07);
            }
            QPushButton:checked {
                background-color: #E3F2FD;
                border: 1px solid #90CAF9;
                color: #1565C0;
            }
            QComboBox {
                background-color: #FFFFFF;
                border: 1px solid rgba(0, 0, 0, 0.14);
                border-radius: 6px;
                padding: 2px 8px;
                color: #2C2C2C;
            }
            QComboBox:hover {
                border: 1px solid #90CAF9;
            }
            QComboBox::drop-down {
                border: none;
                width: 16px;
            }
        """)
        format_layout = QHBoxLayout(self.format_bar)
        format_layout.setContentsMargins(10, 4, 10, 4)
        format_layout.setSpacing(4)

        self.font_combo = QFontComboBox(self.format_bar)
        self.font_combo.setCurrentFont(QFont(self.font_family))
        self.font_combo.setMaximumWidth(125)
        self.font_combo.setToolTip("Tipo de letra")
        self.font_combo.currentFontChanged.connect(self._change_font_family)
        format_layout.addWidget(self.font_combo)

        self.size_combo = QComboBox(self.format_bar)
        self.size_combo.setEditable(True)
        for s in ["8", "9", "10", "11", "12", "14", "16", "18", "20", "24", "28", "36", "48"]:
            self.size_combo.addItem(s)
        self.size_combo.setCurrentText(str(self.font_size))
        self.size_combo.setFixedWidth(48)
        self.size_combo.setToolTip("Tamaño de letra")
        self.size_combo.currentTextChanged.connect(self._change_font_size)
        format_layout.addWidget(self.size_combo)

        self.btn_bold = QPushButton("B", self.format_bar)
        self.btn_bold.setCheckable(True)
        self.btn_bold.setFixedSize(24, 22)
        self.btn_bold.setFont(QFont(self.font_family, 9, QFont.Bold))
        self.btn_bold.setToolTip("Negrita (Ctrl+B)")
        self.btn_bold.clicked.connect(self._toggle_bold)
        format_layout.addWidget(self.btn_bold)

        self.btn_italic = QPushButton("I", self.format_bar)
        self.btn_italic.setCheckable(True)
        self.btn_italic.setFixedSize(24, 22)
        italic_font = QFont(self.font_family, 9)
        italic_font.setItalic(True)
        self.btn_italic.setFont(italic_font)
        self.btn_italic.setToolTip("Cursiva (Ctrl+I)")
        self.btn_italic.clicked.connect(self._toggle_italic)
        format_layout.addWidget(self.btn_italic)

        self.btn_underline = QPushButton("U", self.format_bar)
        self.btn_underline.setCheckable(True)
        self.btn_underline.setFixedSize(24, 22)
        underline_font = QFont(self.font_family, 9)
        underline_font.setUnderline(True)
        self.btn_underline.setFont(underline_font)
        self.btn_underline.setToolTip("Subrayado (Ctrl+U)")
        self.btn_underline.clicked.connect(self._toggle_underline)
        format_layout.addWidget(self.btn_underline)

        self.btn_strike = QPushButton("S", self.format_bar)
        self.btn_strike.setCheckable(True)
        self.btn_strike.setFixedSize(24, 22)
        strike_font = QFont(self.font_family, 9)
        strike_font.setStrikeOut(True)
        self.btn_strike.setFont(strike_font)
        self.btn_strike.setToolTip("Tachado")
        self.btn_strike.clicked.connect(self._toggle_strike)
        format_layout.addWidget(self.btn_strike)

        self.btn_text_color = QPushButton("A", self.format_bar)
        self.btn_text_color.setFixedSize(24, 22)
        self.btn_text_color.setFont(QFont(self.font_family, 9, QFont.Bold))
        self.btn_text_color.setToolTip("Color de texto")
        self.btn_text_color.clicked.connect(self._choose_text_color)
        format_layout.addWidget(self.btn_text_color)

        self.btn_clear_format = QPushButton("", self.format_bar)
        self.btn_clear_format.setIcon(self._create_eraser_icon())
        self.btn_clear_format.setFixedSize(26, 24)
        self.btn_clear_format.setToolTip("Limpiar formato")
        self.btn_clear_format.clicked.connect(self._clear_text_format)
        format_layout.addWidget(self.btn_clear_format)

        self.btn_emoji = QPushButton("😊", self.format_bar)
        self.btn_emoji.setFixedSize(26, 24)
        self.btn_emoji.setFont(QFont(self.font_family, 10))
        self.btn_emoji.setToolTip("Insertar emoticono")
        self.btn_emoji.clicked.connect(self._show_emoji_picker)
        format_layout.addWidget(self.btn_emoji)

        self.btn_draw = QPushButton("✏️", self.format_bar)
        self.btn_draw.setCheckable(True)
        self.btn_draw.setFixedSize(26, 24)
        self.btn_draw.setFont(QFont(self.font_family, 10))
        self.btn_draw.setToolTip("Dibujar en la nota")
        self.btn_draw.clicked.connect(self._toggle_drawing_panel)
        format_layout.addWidget(self.btn_draw)

        format_layout.addStretch()
        self.format_bar.hide()
        main_layout.addWidget(self.format_bar)

        # Editor multilinea
        self.editor = QTextEdit(self)
        self.editor.setFont(QFont(self.font_family, self.font_size))
        self.editor.setFrameShape(QFrame.NoFrame)
        if self.initial_text.lstrip().startswith(("<!DOCTYPE", "<html")):
            self.editor.setHtml(self.initial_text)
        else:
            self.editor.setPlainText(self.initial_text)
        self.editor.textChanged.connect(self._trigger_autosave)
        self.editor.currentCharFormatChanged.connect(self._on_char_format_changed)
        self.editor.setContextMenuPolicy(Qt.CustomContextMenu)
        self.editor.customContextMenuRequested.connect(
            lambda pos: self._show_context_menu(self.editor.mapToGlobal(pos))
        )
        self.content_splitter = QSplitter(Qt.Vertical, self)
        self.content_splitter.setHandleWidth(5)
        self.content_splitter.setStyleSheet(
            "QSplitter::handle { background-color: rgba(0, 0, 0, 0.12); }"
            "QSplitter::handle:hover { background-color: rgba(0, 0, 0, 0.28); }"
        )
        self.content_splitter.addWidget(self.editor)

        # Panel de dibujo a mano alzada (oculto por defecto salvo que tenga dibujo)
        self.drawing_panel = QFrame(self)
        self.drawing_panel.setStyleSheet(
            "QFrame { background-color: rgba(255, 255, 255, 0.45); "
            "border-top: 1px dashed rgba(0, 0, 0, 0.18); }"
        )
        draw_panel_layout = QVBoxLayout(self.drawing_panel)
        draw_panel_layout.setContentsMargins(6, 4, 6, 4)
        draw_panel_layout.setSpacing(2)

        draw_tools = QHBoxLayout()
        draw_tools.setContentsMargins(0, 0, 0, 0)
        draw_tools.setSpacing(4)

        self.btn_pen_color = QPushButton("🎨 Lápiz", self.drawing_panel)
        self.btn_pen_color.setFixedHeight(22)
        self.btn_pen_color.setToolTip("Color del lápiz")
        self.btn_pen_color.clicked.connect(self._choose_pen_color)
        draw_tools.addWidget(self.btn_pen_color)

        self.pen_width_combo = QComboBox(self.drawing_panel)
        self.pen_width_combo.addItems(["2 px", "4 px", "8 px"])
        self.pen_width_combo.setCurrentIndex(0)
        self.pen_width_combo.setFixedHeight(22)
        self.pen_width_combo.setToolTip("Grosor del lápiz")
        self.pen_width_combo.currentTextChanged.connect(
            lambda txt: self.drawing_canvas.set_pen_width(int(txt.split()[0]))
        )
        draw_tools.addWidget(self.pen_width_combo)

        draw_tools.addStretch()

        self.btn_clear_drawing = QPushButton("🗑️", self.drawing_panel)
        self.btn_clear_drawing.setFixedSize(24, 22)
        self.btn_clear_drawing.setToolTip("Borrar dibujo")
        self.btn_clear_drawing.clicked.connect(lambda: self.drawing_canvas.clear_canvas())
        draw_tools.addWidget(self.btn_clear_drawing)

        draw_panel_layout.addLayout(draw_tools)

        self.drawing_canvas = DrawingCanvas(
            self.drawing_panel, on_draw_callback=self._trigger_autosave
        )
        draw_panel_layout.addWidget(self.drawing_canvas)

        if self.initial_drawing:
            self.drawing_canvas.from_base64(self.initial_drawing)
            self.drawing_panel.show()
            self.btn_draw.setChecked(True)
        else:
            self.drawing_panel.hide()

        self.drawing_panel.setMinimumHeight(80)
        self.content_splitter.addWidget(self.drawing_panel)
        self.content_splitter.setStretchFactor(0, 2)
        self.content_splitter.setStretchFactor(1, 1)
        main_layout.addWidget(self.content_splitter, 1)

        # Pie discreto de estado de guardado
        self.footer_frame = QFrame(self)
        footer_layout = QHBoxLayout(self.footer_frame)
        footer_layout.setContentsMargins(10, 2, 10, 4)
        footer_layout.addStretch()

        self.lbl_status = QLabel("✓ Guardado", self.footer_frame)
        self.lbl_status.setFont(QFont(self.font_family, max(7, self.font_size - 2)))
        footer_layout.addWidget(self.lbl_status)
        main_layout.addWidget(self.footer_frame)

        self._has_unsaved_changes = False

        self.title_bar.setContextMenuPolicy(Qt.CustomContextMenu)
        self.title_bar.customContextMenuRequested.connect(
            lambda pos: self._show_context_menu(self.title_bar.mapToGlobal(pos))
        )

    def _setup_shortcuts(self) -> None:
        """Configura los atajos de teclado de la nota."""
        QShortcut(QKeySequence("Ctrl+N"), self, self.on_new_callback)
        QShortcut(QKeySequence("Ctrl+D"), self, self._duplicate_note)
        QShortcut(QKeySequence("Ctrl+W"), self, self._request_close)
        QShortcut(QKeySequence("Ctrl+S"), self, self._manual_save)
        QShortcut(QKeySequence("Ctrl+B"), self, self._toggle_bold)
        QShortcut(QKeySequence("Ctrl+I"), self, self._toggle_italic)
        QShortcut(QKeySequence("Ctrl+U"), self, self._toggle_underline)
        QShortcut(QKeySequence("Escape"), self, self._close_context_menu)

    def _update_datetime(self) -> None:
        """Actualiza fecha y hora en formato dd/mm/YYYY HH:MM."""
        self.lbl_datetime.setText(time.strftime("%d/%m/%Y %H:%M"))

    def _apply_styles(self) -> None:
        """Aplica los colores de la nota, barra de título y fondo del editor."""
        scheme = self.COLOR_PALETTE[self.color_name]
        has_bg = self._bg_pixmap is not None

        header_bg = "rgba(0, 0, 0, 90)" if has_bg else scheme["header"]
        header_fg = "#FFFFFF" if has_bg else scheme["text"]

        self.title_bar.setStyleSheet(
            f"QFrame {{ background-color: {header_bg}; }}"
            f"QLabel {{ color: {header_fg}; background: transparent; }}"
            f"QPushButton {{ background: transparent; color: {header_fg}; border: none; padding: 0 4px; }}"
            f"QPushButton:hover {{ background-color: rgba(255,255,255,40); }}"
        )
        self.btn_close.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {header_fg}; border: none; }}"
            f"QPushButton:hover {{ background-color: #E53935; color: white; }}"
        )

        # Fondo del editor: transparente sobre foto o color elegido
        if self.text_bg_color:
            editor_bg = self.text_bg_color
            editor_fg = "#FFFFFF" if "20, 20, 20" in self.text_bg_color else scheme["text"]
        elif has_bg:
            editor_bg = "transparent"
            editor_fg = "#FFFFFF"
        else:
            editor_bg = scheme["bg"]
            editor_fg = scheme["text"]

        self.editor.setStyleSheet(
            f"QTextEdit {{ background-color: {editor_bg}; color: {editor_fg}; padding: 10px 12px; }}"
        )
        footer_fg = "#EEEEEE" if has_bg else scheme["accent"]
        self.footer_frame.setStyleSheet("background: transparent;")
        self.lbl_status.setStyleSheet(f"color: {footer_fg}; background: transparent;")
        self.format_bar.setStyleSheet(f"""
            QFrame {{
                background-color: {scheme["header"]};
                border: 1px solid {scheme["accent"]};
                border-radius: 8px;
                margin: 4px 6px 2px 6px;
            }}
            QPushButton {{
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 6px;
                color: {scheme["text"]};
                padding: 2px;
            }}
            QPushButton:hover {{
                background-color: rgba(0, 0, 0, 0.08);
            }}
            QPushButton:checked {{
                background-color: {scheme["bg"]};
                border: 1px solid {scheme["accent"]};
                color: {scheme["text"]};
            }}
            QComboBox {{
                background-color: {scheme["bg"]};
                border: 1px solid {scheme["accent"]};
                border-radius: 6px;
                padding: 2px 8px;
                color: {scheme["text"]};
            }}
            QComboBox:hover {{
                border: 1px solid {scheme["text"]};
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 18px;
                border-left: 1px solid rgba(0, 0, 0, 0.12);
            }}
            QComboBox::down-arrow {{
                width: 0;
                height: 0;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 5px solid {scheme["text"]};
            }}
        """)
        self.update()

    def paintEvent(self, event: Any) -> None:
        """Dibuja el fondo de la nota: imagen escalada si existe, o color sólido."""
        painter = QPainter(self)
        if self._bg_pixmap is not None and not self._bg_pixmap.isNull():
            scaled = self._bg_pixmap.scaled(
                self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
            )
            x_off = (scaled.width() - self.width()) // 2
            y_off = (scaled.height() - self.height()) // 2
            painter.drawPixmap(0, 0, scaled, x_off, y_off, self.width(), self.height())
        else:
            painter.fillRect(self.rect(), QColor(self.COLOR_PALETTE[self.color_name]["bg"]))

    def _load_bg_pixmap(self, filepath: str) -> None:
        """Carga la imagen de fondo en QPixmap."""
        if not filepath or not os.path.exists(filepath):
            self._bg_pixmap = None
            self.bg_image_path = ""
            return
        pix = QPixmap(filepath)
        if pix.isNull():
            self._bg_pixmap = None
            self.bg_image_path = ""
        else:
            self._bg_pixmap = pix
            self.bg_image_path = filepath

    def get_data(self) -> Dict[str, Any]:
        """Devuelve el estado serializable de la nota."""
        geom = self.normalGeometry() if self.isMaximized() else self.geometry()
        self.note_x = geom.x()
        self.note_y = geom.y()
        self.note_width = geom.width()
        self.note_height = geom.height()

        return {
            "id": self.note_id,
            "title": self.note_title,
            "x": self.note_x,
            "y": self.note_y,
            "width": self.note_width,
            "height": self.note_height,
            "color": self.color_name,
            "alpha": self.alpha,
            "topmost": self.topmost,
            "text": self.editor.toHtml(),
            "drawing": self.drawing_canvas.to_base64(),
            "archived": self.archived,
            "bg_image": self.bg_image_path,
            "text_bg_color": self.text_bg_color,
        }

    # =========================================================================
    # ARRASTRE EN BARRA DE TÍTULO Y REDIMENSIONAMIENTO POR BORDES
    # =========================================================================

    def eventFilter(self, watched: Any, event: QEvent) -> bool:
        """Maneja el arrastre desde la barra de título y doble clic para renombrar."""
        if watched in (self.title_bar, self.title_label):
            if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                return True
            if event.type() == QEvent.MouseMove and self._drag_pos is not None:
                if not self.isMaximized():
                    self.move(event.globalPosition().toPoint() - self._drag_pos)
                    self._trigger_autosave()
                return True
            if event.type() == QEvent.MouseButtonRelease:
                self._drag_pos = None
                return True
            if event.type() == QEvent.MouseButtonDblClick:
                if watched is self.title_label:
                    self._start_rename_title()
                else:
                    self._toggle_maximize()
                return True
        return super().eventFilter(watched, event)

    def _get_resize_mode(self, pos: QPoint) -> Optional[str]:
        """Detecta si el cursor está sobre un borde para redimensionar."""
        if self.isMaximized():
            return None
        w, h = self.width(), self.height()
        left = pos.x() < self.BORDER_LIMIT
        right = pos.x() > w - self.BORDER_LIMIT
        top = pos.y() < self.BORDER_LIMIT
        bottom = pos.y() > h - self.BORDER_LIMIT

        if top and left: return "nw"
        if top and right: return "ne"
        if bottom and left: return "sw"
        if bottom and right: return "se"
        if top: return "n"
        if bottom: return "s"
        if left: return "w"
        if right: return "e"
        return None

    def mousePressEvent(self, event: Any) -> None:
        if event.button() == Qt.LeftButton:
            mode = self._get_resize_mode(event.position().toPoint())
            if mode:
                self._resize_mode = mode
                self._resize_start_pos = event.globalPosition().toPoint()
                self._resize_start_geom = self.geometry()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: Any) -> None:
        if self._resize_mode and self._resize_start_pos and self._resize_start_geom:
            delta = event.globalPosition().toPoint() - self._resize_start_pos
            g = QRect(self._resize_start_geom)
            min_w, min_h = 180, 150

            if "e" in self._resize_mode:
                g.setWidth(max(min_w, g.width() + delta.x()))
            if "s" in self._resize_mode:
                g.setHeight(max(min_h, g.height() + delta.y()))
            if "w" in self._resize_mode:
                new_w = max(min_w, g.width() - delta.x())
                g.setLeft(g.right() - new_w + 1)
            if "n" in self._resize_mode:
                new_h = max(min_h, g.height() - delta.y())
                g.setTop(g.bottom() - new_h + 1)

            self.setGeometry(g)
            self._trigger_autosave()
            return

        mode = self._get_resize_mode(event.position().toPoint())
        if mode in ("nw", "se"):
            self.setCursor(Qt.SizeFDiagCursor)
        elif mode in ("ne", "sw"):
            self.setCursor(Qt.SizeBDiagCursor)
        elif mode in ("n", "s"):
            self.setCursor(Qt.SizeVerCursor)
        elif mode in ("w", "e"):
            self.setCursor(Qt.SizeHorCursor)
        else:
            self.unsetCursor()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: Any) -> None:
        self._resize_mode = None
        super().mouseReleaseEvent(event)

    # =========================================================================
    # ACCIONES DE BARRA Y MENÚ CONTEXTUAL
    # =========================================================================

    def _toggle_maximize(self) -> None:
        if self.isMaximized():
            self.showNormal()
            self.btn_maximize.setText("🗖")
        else:
            self.showMaximized()
            self.btn_maximize.setText("🗗")
        self._trigger_autosave()

    def _toggle_always_on_top(self) -> None:
        self.topmost = not self.topmost
        self.btn_always_on_top.setText("📌 [✓]" if self.topmost else "📌 [  ]")
        self._apply_window_flags()
        self.show()
        self._trigger_autosave()

    def _start_rename_title(self) -> None:
        self.title_label.hide()
        self.title_edit.setText(self.note_title)
        self.title_edit.selectAll()
        self.title_edit.show()
        self.title_edit.setFocus()

    def _finish_rename_title(self) -> None:
        if not self.title_edit.isVisible():
            return
        new_title = self.title_edit.text().strip()
        if new_title:
            self.note_title = new_title
            self.setWindowTitle(self.note_title)
            self.title_label.setText(self.note_title)
            self._trigger_autosave()
        self.title_edit.hide()
        self.title_label.show()

    def _show_context_menu(self, global_pos: QPoint) -> None:
        menu = QMenu(self)
        self._active_menu = menu

        menu.addAction("Nueva Nota  (Ctrl+N)", self.on_new_callback)
        menu.addAction("Renombrar título", self._start_rename_title)
        menu.addAction("Duplicar  (Ctrl+D)", self._duplicate_note)
        menu.addAction("Cerrar  (Ctrl+W)", self._request_close)
        menu.addAction("Eliminar definitivamente", lambda: self.on_delete_callback(self.note_id, True))

        if self.get_archived_callback and self.on_restore_callback:
            archived_menu = menu.addMenu("Notas guardadas (Recuperar)")
            archived_list = self.get_archived_callback()
            if not archived_list:
                empty_act = QAction("(No hay notas guardadas)", archived_menu)
                empty_act.setEnabled(False)
                archived_menu.addAction(empty_act)
            else:
                for item in archived_list:
                    nid = item.get("id")
                    ntitle = item.get("title", f"Nota #{nid}")
                    archived_menu.addAction(ntitle, lambda checked=False, i=nid: self.on_restore_callback(i))

        if self.on_open_manager_callback:
            menu.addAction("Administrador de notas...", self.on_open_manager_callback)

        menu.addSeparator()

        topmost_label = "Always On Top: [✓] Activo" if self.topmost else "Always On Top: [  ] Inactivo"
        menu.addAction(topmost_label, self._toggle_always_on_top)

        color_menu = menu.addMenu("Color")
        for col in self.COLOR_PALETTE.keys():
            indicator = " ✓" if col == self.color_name else ""
            color_menu.addAction(f"{col.capitalize()}{indicator}", lambda checked=False, c=col: self._change_color(c))

        alpha_menu = menu.addMenu("Transparencia")
        transparencies = [(0, 1.0), (10, 0.90), (20, 0.80), (30, 0.70), (50, 0.50), (70, 0.30), (100, 0.10)]
        for percent, a in transparencies:
            indicator = " ✓" if abs(a - self.alpha) < 0.03 else ""
            alpha_menu.addAction(f"{percent}%{indicator}", lambda checked=False, v=a: self._change_alpha(v))

        bg_menu = menu.addMenu("Imagen de fondo")
        bg_menu.addAction("Seleccionar imagen...", self._select_bg_image)
        if self.bg_image_path:
            bg_menu.addAction("Quitar imagen", self._clear_bg_image)

        text_bg_menu = menu.addMenu("Color de fondo del texto")
        for label, val in self.TEXT_BG_OPTIONS.items():
            indicator = " ✓" if val == self.text_bg_color else ""
            text_bg_menu.addAction(f"{label}{indicator}", lambda checked=False, v=val: self._change_text_bg(v))

        menu.addSeparator()
        menu.addAction("Salir de la aplicación", self.on_exit_callback)
        menu.exec(global_pos)

    def _close_context_menu(self) -> None:
        if self._active_menu:
            self._active_menu.close()

    def _change_color(self, color_name: str) -> None:
        self.color_name = color_name
        self._apply_styles()
        self._trigger_autosave()

    def _change_alpha(self, alpha_value: float) -> None:
        self.alpha = alpha_value
        self.setWindowOpacity(alpha_value)
        self._trigger_autosave()

    def _change_text_bg(self, bg_value: Optional[str]) -> None:
        self.text_bg_color = bg_value
        self._apply_styles()
        self._trigger_autosave()

    def _select_bg_image(self) -> None:
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen de fondo",
            "",
            "Imágenes (*.png *.jpg *.jpeg *.gif *.bmp *.webp);;Todos los archivos (*.*)",
        )
        if filepath:
            self._load_bg_pixmap(filepath)
            if self._bg_pixmap is None:
                QMessageBox.warning(self, "Error", "No se pudo cargar la imagen seleccionada.")
            else:
                self._apply_styles()
                self._trigger_autosave()

    def _clear_bg_image(self) -> None:
        self.bg_image_path = ""
        self._bg_pixmap = None
        self._apply_styles()
        self._trigger_autosave()

    def _duplicate_note(self) -> None:
        current_data = self.get_data()
        current_data["x"] += 30
        current_data["y"] += 30
        current_data.pop("id", None)
        self.on_duplicate_callback(current_data)

    def _set_unsaved_state(self, unsaved: bool) -> None:
        self._has_unsaved_changes = unsaved
        if hasattr(self, "lbl_status"):
            self.lbl_status.setText("● Sin guardar" if unsaved else "✓ Guardado")

    def _request_close(self) -> None:
        if self._has_unsaved_changes:
            msg = QMessageBox(self)
            msg.setWindowTitle("Cambios sin guardar")
            msg.setText("Tienes cambios sin guardar en esta nota. ¿Deseas guardarlos antes de cerrar?")
            msg.setIcon(QMessageBox.Question)
            btn_save = msg.addButton("Guardar", QMessageBox.AcceptRole)
            btn_discard = msg.addButton("Descartar", QMessageBox.DestructiveRole)
            btn_cancel = msg.addButton("Cancelar", QMessageBox.RejectRole)
            msg.setDefaultButton(btn_save)
            msg.exec()

            clicked = msg.clickedButton()
            if clicked == btn_cancel:
                return
            if clicked == btn_save:
                self._manual_save()
            elif clicked == btn_discard:
                self._save_timer.stop()

        self.on_delete_callback(self.note_id, False)

    def _trigger_autosave(self) -> None:
        self._set_unsaved_state(True)

    def _execute_save(self) -> None:
        self.on_change_callback()
        self._set_unsaved_state(False)

    def _manual_save(self) -> None:
        self._save_timer.stop()
        self.on_change_callback()
        self._set_unsaved_state(False)
        self.btn_save.setText("✓")
        QTimer.singleShot(1200, lambda: self.btn_save.setText("💾") if self.isVisible() else None)

    @staticmethod
    def _create_eraser_icon() -> QIcon:
        """Dibuja un ícono vectorial minimalista de goma de borrar."""
        pixmap = QPixmap(16, 16)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(8, 8)
        painter.rotate(-35)
        # Mitad rosa/roja de la goma
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#E57373"))
        painter.drawRoundedRect(-6, -3, 7, 6, 1.5, 1.5)
        # Mitad azul/gris de la goma
        painter.setBrush(QColor("#64B5F6"))
        painter.drawRoundedRect(0, -3, 6, 6, 1.5, 1.5)
        # Borde sutil
        painter.setPen(QColor("#424242"))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(-6, -3, 12, 6, 1.5, 1.5)
        painter.end()
        return QIcon(pixmap)

    def _show_games_menu(self) -> None:
        menu = QMenu(self)
        menu.addAction("🐍 Viborita", self._open_snake_game)
        menu.addAction("🧱 Tetris", self._open_tetris_game)
        menu.exec(self.btn_game.mapToGlobal(QPoint(0, self.btn_game.height())))

    def _open_snake_game(self) -> None:
        if not hasattr(self, "_snake_window") or self._snake_window is None:
            self._snake_window = SnakeGameWindow(self)
        self._snake_window.show()
        self._snake_window.raise_()
        self._snake_window.activateWindow()

    def _open_tetris_game(self) -> None:
        if not hasattr(self, "_tetris_window") or self._tetris_window is None:
            self._tetris_window = TetrisGameWindow(self)
        self._tetris_window.show()
        self._tetris_window.raise_()
        self._tetris_window.activateWindow()

    def _toggle_format_bar(self) -> None:
        visible = not self.format_bar.isVisible()
        self.format_bar.setVisible(visible)
        self.btn_format.setChecked(visible)

    def _toggle_drawing_panel(self) -> None:
        visible = not self.drawing_panel.isVisible()
        self.drawing_panel.setVisible(visible)
        self.btn_draw.setChecked(visible)

    def _choose_pen_color(self) -> None:
        color = QColorDialog.getColor(
            self.drawing_canvas.get_pen_color(), self, "Seleccionar color del lápiz"
        )
        if color.isValid():
            self.drawing_canvas.set_pen_color(color)

    def _show_emoji_picker(self) -> None:
        emojis: List[str] = []
        ranges = [
            (0x1F600, 0x1F64F),  # Emoticonos
            (0x1F910, 0x1F976),  # Caras y gestos adicionales
            (0x1F440, 0x1F4AF),  # Manos, personas, símbolos
            (0x1F300, 0x1F3AD),  # Clima, naturaleza, comida, actividades
            (0x1F4B0, 0x1F53D),  # Objetos, oficina, símbolos
            (0x1F680, 0x1F6C5),  # Transporte y lugares
        ]
        for start, end in ranges:
            for code in range(start, end + 1):
                emojis.append(chr(code))
                if len(emojis) >= 500:
                    break
            if len(emojis) >= 500:
                break

        lang_maps = {
            "Español (AR)": {
                "feliz": "grin smile happy", "alegre": "grin smile", "risa": "joy laugh",
                "amor": "heart love", "corazon": "heart", "corazón": "heart",
                "fuego": "fire", "estrella": "star", "sol": "sun", "luna": "moon",
                "casa": "house home", "auto": "car automobile", "bondi": "bus",
                "bici": "bicycle", "cafe": "coffee", "café": "coffee", "mate": "mate beverage",
                "birra": "beer", "cerveza": "beer", "libro": "book", "reloj": "clock",
                "mano": "hand", "bien": "thumbs up", "ok": "thumbs up ok",
                "mal": "thumbs down", "triste": "cry sad", "enojado": "angry",
                "fiesta": "party", "cohete": "rocket", "idea": "bulb",
                "dinero": "money dollar", "guita": "money dollar", "plata": "money dollar",
                "musica": "music note", "música": "music note", "comida": "food",
                "agua": "water", "flor": "flower", "lluvia": "rain", "nieve": "snow",
                "avion": "airplane", "avión": "airplane", "compu": "computer laptop",
                "laburo": "briefcase computer", "celu": "phone mobile",
                "llave": "key", "candado": "lock", "campana": "bell",
            },
            "English": {},
            "Português": {
                "feliz": "grin smile happy", "riso": "joy laugh", "amor": "heart love",
                "coracao": "heart", "coração": "heart", "fogo": "fire",
                "estrela": "star", "sol": "sun", "lua": "moon", "casa": "house home",
                "carro": "car automobile", "cafe": "coffee", "café": "coffee",
                "livro": "book", "relogio": "clock", "relógio": "clock",
                "mao": "hand", "mão": "hand", "triste": "cry sad",
                "festa": "party", "foguete": "rocket", "ideia": "bulb",
                "dinheiro": "money dollar", "musica": "music note", "música": "music note",
                "agua": "water", "água": "water", "flor": "flower",
            },
        }
        placeholders = {
            "Español (AR)": "Buscar emoji (ej: feliz, mate, fuego)...",
            "English": "Search emoji (e.g. smile, heart, fire)...",
            "Português": "Buscar emoji (ex: feliz, fogo, amor)...",
        }

        menu = QMenu(self)
        wrapper = QWidget(menu)
        wrapper_layout = QVBoxLayout(wrapper)
        wrapper_layout.setContentsMargins(6, 6, 6, 6)
        wrapper_layout.setSpacing(4)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        top_bar.setSpacing(4)

        search_input = QLineEdit(wrapper)
        search_input.setPlaceholderText(placeholders["Español (AR)"])
        search_input.setClearButtonEnabled(True)
        top_bar.addWidget(search_input, 1)

        lang_combo = QComboBox(wrapper)
        lang_combo.addItems(["Español (AR)", "English", "Português"])
        lang_combo.setCurrentText("Español (AR)")
        lang_combo.setToolTip("Idioma del buscador")
        top_bar.addWidget(lang_combo)

        wrapper_layout.addLayout(top_bar)

        scroll = QScrollArea(wrapper)
        scroll.setWidgetResizable(True)
        scroll.setFixedSize(280, 230)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        grid = QGridLayout(container)
        grid.setContentsMargins(2, 2, 2, 2)
        grid.setSpacing(2)

        emoji_buttons: List[tuple] = []
        for idx, emoji in enumerate(emojis):
            name = unicodedata.name(emoji, "").lower()
            btn = QPushButton(emoji, container)
            btn.setFixedSize(28, 28)
            btn.setToolTip(name.title() if name else emoji)
            btn.setStyleSheet(
                "QPushButton { border: none; border-radius: 4px; font-size: 14px; }"
                "QPushButton:hover { background-color: rgba(0, 0, 0, 0.1); }"
            )
            btn.clicked.connect(lambda _=False, e=emoji, m=menu: self._insert_emoji(e, m))
            grid.addWidget(btn, idx // 8, idx % 8)
            emoji_buttons.append((btn, name))

        def _filter_emojis(text: str) -> None:
            query = text.strip().lower()
            current_lang = lang_combo.currentText()
            lang_dict = lang_maps.get(current_lang, {})
            terms = query.split() if query else []
            if query:
                for k, v in lang_dict.items():
                    if query in k or k in query:
                        terms.extend(v.split())
            visible_idx = 0
            for btn, name in emoji_buttons:
                match = not terms or any(t in name for t in terms)
                btn.setVisible(match)
                if match:
                    grid.addWidget(btn, visible_idx // 8, visible_idx % 8)
                    visible_idx += 1

        def _on_lang_changed(lang: str) -> None:
            search_input.setPlaceholderText(placeholders.get(lang, placeholders["Español (AR)"]))
            _filter_emojis(search_input.text())

        search_input.textChanged.connect(_filter_emojis)
        lang_combo.currentTextChanged.connect(_on_lang_changed)

        scroll.setWidget(container)
        wrapper_layout.addWidget(scroll)

        action = QWidgetAction(menu)
        action.setDefaultWidget(wrapper)
        menu.addAction(action)
        search_input.setFocus()
        menu.exec(self.btn_emoji.mapToGlobal(QPoint(0, self.btn_emoji.height())))

    def _insert_emoji(self, emoji: str, menu: QMenu) -> None:
        menu.close()
        self.editor.insertPlainText(emoji)
        self.editor.setFocus()
        self._trigger_autosave()

    def _merge_char_format(self, fmt: QTextCharFormat) -> None:
        """Aplica un formato de carácter a la selección actual o al cursor."""
        cursor = self.editor.textCursor()
        if not cursor.hasSelection():
            cursor.select(cursor.SelectionType.WordUnderCursor) if False else None
        self.editor.mergeCurrentCharFormat(fmt)
        self.editor.setFocus()
        self._trigger_autosave()

    def _toggle_bold(self) -> None:
        fmt = QTextCharFormat()
        is_bold = self.editor.fontWeight() == QFont.Bold
        fmt.setFontWeight(QFont.Normal if is_bold else QFont.Bold)
        self._merge_char_format(fmt)

    def _toggle_italic(self) -> None:
        fmt = QTextCharFormat()
        fmt.setFontItalic(not self.editor.fontItalic())
        self._merge_char_format(fmt)

    def _toggle_underline(self) -> None:
        fmt = QTextCharFormat()
        fmt.setFontUnderline(not self.editor.fontUnderline())
        self._merge_char_format(fmt)

    def _toggle_strike(self) -> None:
        fmt = QTextCharFormat()
        fmt.setFontStrikeOut(not self.editor.currentCharFormat().fontStrikeOut())
        self._merge_char_format(fmt)

    def _change_font_family(self, font: QFont) -> None:
        fmt = QTextCharFormat()
        fmt.setFontFamily(font.family())
        self._merge_char_format(fmt)

    def _change_font_size(self, size_text: str) -> None:
        try:
            size = float(size_text)
        except ValueError:
            return
        if 6 <= size <= 96:
            fmt = QTextCharFormat()
            fmt.setFontPointSize(size)
            self._merge_char_format(fmt)

    def _choose_text_color(self) -> None:
        current_color = self.editor.textColor()
        color = QColorDialog.getColor(current_color, self, "Seleccionar color de texto")
        if color.isValid():
            fmt = QTextCharFormat()
            fmt.setForeground(color)
            self._merge_char_format(fmt)

    def _clear_text_format(self) -> None:
        fmt = QTextCharFormat()
        fmt.setFontFamily(self.font_family)
        fmt.setFontPointSize(self.font_size)
        fmt.setFontWeight(QFont.Normal)
        fmt.setFontItalic(False)
        fmt.setFontUnderline(False)
        fmt.setFontStrikeOut(False)
        fmt.clearForeground()
        self.editor.setCurrentCharFormat(fmt)
        self.editor.setFocus()
        self._trigger_autosave()

    def _on_char_format_changed(self, fmt: QTextCharFormat) -> None:
        """Sincroniza los controles de la barra de formato con el cursor actual."""
        self.btn_bold.blockSignals(True)
        self.btn_italic.blockSignals(True)
        self.btn_underline.blockSignals(True)
        self.btn_strike.blockSignals(True)
        self.font_combo.blockSignals(True)
        self.size_combo.blockSignals(True)

        self.btn_bold.setChecked(fmt.fontWeight() == QFont.Bold)
        self.btn_italic.setChecked(fmt.fontItalic())
        self.btn_underline.setChecked(fmt.fontUnderline())
        self.btn_strike.setChecked(fmt.fontStrikeOut())

        family = fmt.fontFamily() or self.font_family
        self.font_combo.setCurrentFont(QFont(family))

        pt_size = fmt.fontPointSize()
        if pt_size > 0:
            self.size_combo.setCurrentText(str(int(pt_size)))
        else:
            self.size_combo.setCurrentText(str(self.font_size))

        self.btn_bold.blockSignals(False)
        self.btn_italic.blockSignals(False)
        self.btn_underline.blockSignals(False)
        self.btn_strike.blockSignals(False)
        self.font_combo.blockSignals(False)
        self.size_combo.blockSignals(False)
