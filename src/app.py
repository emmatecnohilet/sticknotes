import tkinter as tk
from typing import Any, Dict, List, Optional
from src.settings import Settings
from src.storage import Storage
from src.note_window import NoteWindow
from src.notes_manager import NotesManagerWindow

class Application:
    """Controlador central de la aplicación. Maneja el ciclo de vida de las ventanas y sincronización con disco."""
    
    def __init__(self) -> None:
        # Ventana raíz oculta requerida por Tkinter
        self.root = tk.Tk()
        self.root.withdraw()
        
        # Inicializar módulos auxiliares
        self.settings = Settings()
        self.storage = Storage(backup_interval_seconds=300)
        
        # Listado de ventanas de notas activas y notas archivadas (guardadas para recuperar)
        self.windows: Dict[int, NoteWindow] = {}
        self.archived_notes: Dict[int, Dict[str, Any]] = {}
        self.manager_window: Optional[NotesManagerWindow] = None
        
        # Cargar datos e instanciar ventanas guardadas
        self._load_and_create_notes()

        # Iniciar guardado automático periódico (por defecto cada 30 segundos)
        self._schedule_periodic_autosave()

    def _load_and_create_notes(self) -> None:
        """Carga los datos almacenados y recrea las notas activas. Si no hay activas, crea una por defecto."""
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
            # Crear una nota inicial predeterminada
            default_note = {
                "x": 150,
                "y": 150,
                "width": 300,
                "height": 250,
                "color": self.settings.get("default_color", "yellow"),
                "alpha": self.settings.get("default_alpha", 0.95),
                "topmost": self.settings.get("always_on_top", True),
                "text": "",
                "archived": False
            }
            self.create_note(default_note)

    def create_note(self, data: Dict[str, Any], note_id: Optional[int] = None) -> None:
        """Crea e inicializa una ventana NoteWindow con un ID único."""
        if note_id is None:
            # Asignar un ID único autoincremental considerando activas y archivadas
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
            font_size=self.settings.get("font_size", 10)
        )
        
        self.windows[note_id] = window
        self.save_all_notes()

    def create_new_empty_note(self) -> None:
        """Crea una nota vacía en una posición por defecto o desplazada ligeramente de las existentes."""
        x, y = 200, 200
        if self.windows:
            # Desplazar la nueva nota a partir de la última nota creada
            last_window = list(self.windows.values())[-1]
            try:
                geom = last_window.geometry().split("+")
                x = int(geom[1]) + 40
                y = int(geom[2]) + 40
            except (IndexError, ValueError):
                pass
                
        new_data = {
            "x": x,
            "y": y,
            "width": 300,
            "height": 250,
            "color": self.settings.get("default_color", "yellow"),
            "alpha": self.settings.get("default_alpha", 0.95),
            "topmost": self.settings.get("always_on_top", True),
            "text": ""
        }
        self.create_note(new_data)

    def delete_note(self, note_id: int, permanent: bool = False) -> None:
        """Cierra una nota. Si permanent=False, la archiva para poder recuperarla luego."""
        if note_id in self.windows:
            window = self.windows.pop(note_id)
            if not permanent:
                data = window.get_data()
                data["archived"] = True
                self.archived_notes[note_id] = data
            window.destroy()
            self.save_all_notes()
        elif permanent and note_id in self.archived_notes:
            self.archived_notes.pop(note_id)
            self.save_all_notes()
            
        # Si no quedan notas abiertas, cerrar la aplicación por completo
        if not self.windows:
            self.exit_application()

    def restore_note(self, note_id: int) -> None:
        """Recupera una nota archivada y la vuelve a abrir en pantalla."""
        if note_id in self.archived_notes:
            data = self.archived_notes.pop(note_id)
            data["archived"] = False
            self.create_note(data, note_id)

    def get_archived_notes(self) -> List[Dict[str, Any]]:
        """Devuelve la lista de notas archivadas disponibles para recuperar."""
        return list(self.archived_notes.values())

    def get_all_notes_summary(self) -> List[Dict[str, Any]]:
        """Devuelve todas las notas (abiertas y archivadas) para el administrador."""
        all_notes: List[Dict[str, Any]] = []
        for window in self.windows.values():
            try:
                if window.winfo_exists():
                    all_notes.append(window.get_data())
            except tk.TclError:
                pass
        all_notes.extend(self.archived_notes.values())
        return all_notes

    def delete_multiple_notes(self, note_ids: List[int]) -> None:
        """Elimina definitivamente múltiples notas seleccionadas desde el administrador."""
        for nid in note_ids:
            if nid in self.windows:
                window = self.windows.pop(nid)
                try:
                    window.destroy()
                except tk.TclError:
                    pass
            elif nid in self.archived_notes:
                self.archived_notes.pop(nid)

        self.save_all_notes()
        if not self.windows:
            self.exit_application()

    def open_notes_manager(self) -> None:
        """Abre o trae al frente la ventana del Administrador de Notas."""
        if self.manager_window is not None and self.manager_window.winfo_exists():
            self.manager_window.refresh_list()
            self.manager_window.lift()
            return
        self.manager_window = NotesManagerWindow(
            get_all_notes_callback=self.get_all_notes_summary,
            on_delete_multiple_callback=self.delete_multiple_notes,
            on_restore_callback=self.restore_note,
            font_family=self.settings.get("font", "Segoe UI"),
            font_size=self.settings.get("font_size", 10),
        )

    def save_all_notes(self) -> None:
        """Serializa y persiste todas las notas abiertas y archivadas al archivo JSON."""
        notes_data: List[Dict[str, Any]] = []
        for window in self.windows.values():
            try:
                # Evitar ventanas destruidas en el ciclo
                if window.winfo_exists():
                    notes_data.append(window.get_data())
            except tk.TclError:
                pass
        notes_data.extend(self.archived_notes.values())
                
        self.storage.save_notes(notes_data)

    def exit_application(self) -> None:
        """Cierra todas las ventanas y sale limpiamente del bucle principal de Tkinter."""
        self.save_all_notes()
        # Destruir todas las ventanas activas
        for window in list(self.windows.values()):
            try:
                window.destroy()
            except tk.TclError:
                pass
        self.windows.clear()
        self.root.quit()

    def _schedule_periodic_autosave(self) -> None:
        """Programa un guardado automático periódico cada N milisegundos (30s por defecto)."""
        interval_ms = int(self.settings.get("periodic_autosave_ms", 30000))
        self.root.after(interval_ms, self._run_periodic_autosave)

    def _run_periodic_autosave(self) -> None:
        """Ejecuta el guardado periódico y vuelve a programar el siguiente ciclo."""
        if self.windows:
            self.save_all_notes()
        self._schedule_periodic_autosave()

    def run(self) -> None:
        """Inicia el bucle principal de ejecución de Tkinter."""
        self.root.mainloop()
