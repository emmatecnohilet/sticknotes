from typing import Any, Callable, Dict, List

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QTextDocumentFragment
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class NotesManagerWindow(QWidget):
    """Ventana para administrar todas las notas (abiertas y guardadas) y eliminar múltiples a la vez."""

    def __init__(
        self,
        get_all_notes_callback: Callable[[], List[Dict[str, Any]]],
        on_delete_multiple_callback: Callable[[List[int]], None],
        on_restore_callback: Callable[[int], None],
        font_family: str = "Segoe UI",
        font_size: int = 10,
    ) -> None:
        super().__init__()
        self.get_all_notes_callback = get_all_notes_callback
        self.on_delete_multiple_callback = on_delete_multiple_callback
        self.on_restore_callback = on_restore_callback
        self.font_family = font_family
        self.font_size = font_size

        self.setWindowTitle("Administrador de Notas")
        self.resize(460, 380)
        self.setMinimumSize(380, 300)
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

        self._note_ids: List[int] = []
        self._setup_ui()
        self.refresh_list()
        self.show()

    def _setup_ui(self) -> None:
        """Construye la interfaz del administrador de notas."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header = QLabel("Selecciona una o varias notas (Ctrl / Shift + clic):", self)
        header.setFont(QFont(self.font_family, self.font_size, QFont.Bold))
        layout.addWidget(header)

        self.listbox = QListWidget(self)
        self.listbox.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.listbox.setFont(QFont(self.font_family, self.font_size))
        layout.addWidget(self.listbox, 1)

        sel_layout = QHBoxLayout()
        btn_all = QPushButton("Seleccionar todas", self)
        btn_all.clicked.connect(self.listbox.selectAll)
        sel_layout.addWidget(btn_all)

        btn_none = QPushButton("Deseleccionar", self)
        btn_none.clicked.connect(self.listbox.clearSelection)
        sel_layout.addWidget(btn_none)
        sel_layout.addStretch()
        layout.addLayout(sel_layout)

        btn_layout = QHBoxLayout()
        btn_restore = QPushButton("Abrir / Recuperar", self)
        btn_restore.clicked.connect(self._restore_selected)
        btn_layout.addWidget(btn_restore)

        btn_delete = QPushButton("Eliminar seleccionadas", self)
        btn_delete.setStyleSheet(
            "QPushButton { background-color: #E53935; color: white; font-weight: bold; padding: 6px 12px; }"
            "QPushButton:hover { background-color: #C62828; }"
        )
        btn_delete.clicked.connect(self._delete_selected)
        btn_layout.addWidget(btn_delete)

        btn_layout.addStretch()
        btn_close = QPushButton("Cerrar", self)
        btn_close.clicked.connect(self.close)
        btn_layout.addWidget(btn_close)
        layout.addLayout(btn_layout)

    def refresh_list(self) -> None:
        """Recarga la lista de notas abiertas y guardadas."""
        self.listbox.clear()
        self._note_ids.clear()

        for note in self.get_all_notes_callback():
            nid = note.get("id")
            if nid is None:
                continue
            status = "Guardada" if note.get("archived", False) else "Abierta"
            title = note.get("title", f"Nota #{nid}")
            raw_text = note.get("text", "")
            if raw_text.lstrip().startswith(("<!DOCTYPE", "<html")):
                raw_text = QTextDocumentFragment.fromHtml(raw_text).toPlainText()
            preview = raw_text.replace("\n", " ").strip()
            if len(preview) > 35:
                preview = preview[:35] + "..."
            label = f"[{status}] {title}" + (f" — {preview}" if preview else "")
            self.listbox.addItem(label)
            self._note_ids.append(nid)

    def _get_selected_ids(self) -> List[int]:
        """Devuelve los IDs de las notas seleccionadas en la lista."""
        return [self._note_ids[idx.row()] for idx in self.listbox.selectedIndexes() if idx.row() < len(self._note_ids)]

    def _restore_selected(self) -> None:
        selected_ids = self._get_selected_ids()
        if not selected_ids:
            return
        for nid in selected_ids:
            self.on_restore_callback(nid)
        self.refresh_list()

    def _delete_selected(self) -> None:
        selected_ids = self._get_selected_ids()
        if not selected_ids:
            QMessageBox.information(self, "Administrador de Notas", "Selecciona al menos una nota para eliminar.")
            return

        reply = QMessageBox.question(
            self,
            "Confirmar eliminación",
            f"¿Eliminar definitivamente {len(selected_ids)} nota(s) seleccionada(s)? Esta acción no se puede deshacer.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.on_delete_multiple_callback(selected_ids)
            if self.isVisible():
                self.refresh_list()
