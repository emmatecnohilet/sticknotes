import sys
from typing import Any, Dict, List, Optional

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from src.note_window import NoteWindow
from src.notes_manager import NotesManagerWindow
from src.settings import Settings
from src.storage import Storage


class Application:
    """Controlador central de la aplicación en PySide6."""

    def __init__(self) -> None:
        self.qt_app = QApplication.instance() or QApplication(sys.argv)
        self.qt_app.setQuitOnLastWindowClosed(False)

        self.settings = Settings()
        self.storage = Storage(backup_interval_seconds=300)

        self.windows: Dict[int, NoteWindow] = {}
        self.archived_notes: Dict[int, Dict[str, Any]] = {}
        self.manager_window: Optional[NotesManagerWindow] = None

        self._load_and_create_notes()

        # Guardado automático periódico (30s por defecto)
        self._periodic_timer = QTimer()
        interval_ms = int(self.settings.get("periodic_autosave_ms", 30000))
        self._periodic_timer.timeout.connect(self._run_periodic_autosave)
        self._periodic_timer.start(interval_ms)

    def _load_and_create_notes(self) -> None:
        """Carga los datos almacenados y recrea las notas activas."""
        notes_data = self.storage.load_notes()

        for note_data in notes_data:
            note_id = note_data.get("id")
            if note_id is None:
                continue
            if note_data.get("archived", False):
                self.archived_notes[note_id] = note_data
            else:
                self.create_note(note_data, note_id)

        if not self.windows:
            default_note = {
                "x": 150,
                "y": 150,
                "width": 300,
                "height": 250,
                "color": self.settings.get("default_color", "yellow"),
                "alpha": self.settings.get("default_alpha", 0.95),
                "topmost": self.settings.get("always_on_top", True),
                "text": "",
                "archived": False,
            }
            self.create_note(default_note)

    def create_note(self, data: Dict[str, Any], note_id: Optional[int] = None) -> None:
        """Crea e inicializa una ventana NoteWindow con un ID único."""
        if note_id is None:
            existing_ids = list(self.windows.keys()) + list(self.archived_notes.keys())
            note_id = max(existing_ids) + 1 if existing_ids else 1

        window = NoteWindow(
            note_id=note_id,
            data=data,
            on_change_callback=self.save_all_notes,
            on_duplicate_callback=self.create_note,
            on_delete_callback=self.delete_note,
            on_new_callback=self.create_new_empty_note,
            on_exit_callback=self.exit_application,
            on_restore_callback=self.restore_note,
            get_archived_callback=self.get_archived_notes,
            on_open_manager_callback=self.open_notes_manager,
            font_family=self.settings.get("font", "Segoe UI"),
            font_size=self.settings.get("font_size", 10),
            show_datetime=self.settings.get("show_datetime", True),
        )
        self.windows[note_id] = window
        self.save_all_notes()

    def create_new_empty_note(self) -> None:
        """Crea una nota vacía desplazada respecto a la última nota abierta."""
        x, y = 200, 200
        if self.windows:
            last_window = list(self.windows.values())[-1]
            geom = last_window.geometry()
            x = geom.x() + 40
            y = geom.y() + 40

        new_data = {
            "x": x,
            "y": y,
            "width": 300,
            "height": 250,
            "color": self.settings.get("default_color", "yellow"),
            "alpha": self.settings.get("default_alpha", 0.95),
            "topmost": self.settings.get("always_on_top", True),
            "text": "",
            "archived": False,
        }
        self.create_note(new_data)

    def delete_note(self, note_id: int, permanent: bool = False) -> None:
        """Cierra una nota. Si permanent=False, la archiva para recuperarla luego."""
        if note_id in self.windows:
            window = self.windows.pop(note_id)
            if not permanent:
                data = window.get_data()
                data["archived"] = True
                self.archived_notes[note_id] = data
            window.close()
            window.deleteLater()
            self.save_all_notes()
        elif permanent and note_id in self.archived_notes:
            self.archived_notes.pop(note_id)
            self.save_all_notes()

        if not self.windows:
            self.exit_application()

    def restore_note(self, note_id: int) -> None:
        """Recupera una nota archivada y la vuelve a abrir."""
        if note_id in self.archived_notes:
            data = self.archived_notes.pop(note_id)
            data["archived"] = False
            self.create_note(data, note_id)

    def get_archived_notes(self) -> List[Dict[str, Any]]:
        return list(self.archived_notes.values())

    def get_all_notes_summary(self) -> List[Dict[str, Any]]:
        all_notes: List[Dict[str, Any]] = []
        for window in self.windows.values():
            all_notes.append(window.get_data())
        all_notes.extend(self.archived_notes.values())
        return all_notes

    def delete_multiple_notes(self, note_ids: List[int]) -> None:
        for nid in note_ids:
            if nid in self.windows:
                window = self.windows.pop(nid)
                window.close()
                window.deleteLater()
            elif nid in self.archived_notes:
                self.archived_notes.pop(nid)

        self.save_all_notes()
        if not self.windows:
            self.exit_application()

    def open_notes_manager(self) -> None:
        if self.manager_window is not None and self.manager_window.isVisible():
            self.manager_window.refresh_list()
            self.manager_window.raise_()
            self.manager_window.activateWindow()
            return
        self.manager_window = NotesManagerWindow(
            get_all_notes_callback=self.get_all_notes_summary,
            on_delete_multiple_callback=self.delete_multiple_notes,
            on_restore_callback=self.restore_note,
            font_family=self.settings.get("font", "Segoe UI"),
            font_size=self.settings.get("font_size", 10),
        )

    def save_all_notes(self) -> None:
        notes_data: List[Dict[str, Any]] = [w.get_data() for w in self.windows.values()]
        notes_data.extend(self.archived_notes.values())
        self.storage.save_notes(notes_data)

    def _run_periodic_autosave(self) -> None:
        if self.windows:
            self.save_all_notes()

    def exit_application(self) -> None:
        self.save_all_notes()
        for window in list(self.windows.values()):
            window.close()
        self.windows.clear()
        self.qt_app.quit()

    def run(self) -> None:
        sys.exit(self.qt_app.exec())
