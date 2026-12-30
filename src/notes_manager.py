import tkinter as tk
from tkinter import messagebox
from typing import Any, Callable, Dict, List


class NotesManagerWindow(tk.Toplevel):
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

        self.title("Administrador de Notas")
        self.geometry("460x380")
        self.minsize(380, 300)
        self.attributes("-topmost", True)

        self._note_ids: List[int] = []
        self._setup_ui()
        self.refresh_list()

    def _setup_ui(self) -> None:
        """Construye la interfaz del administrador de notas."""
        header = tk.Label(
            self,
            text="Selecciona una o varias notas (Ctrl / Shift + clic):",
            font=(self.font_family, self.font_size, "bold"),
            anchor="w",
        )
        header.pack(fill=tk.X, padx=12, pady=(10, 4))

        list_frame = tk.Frame(self)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)

        scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL)
        self.listbox = tk.Listbox(
            list_frame,
            selectmode=tk.EXTENDED,
            font=(self.font_family, self.font_size),
            yscrollcommand=scrollbar.set,
            activestyle="none",
        )
        scrollbar.config(command=self.listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Barra de botones de selección rápida
        sel_frame = tk.Frame(self)
        sel_frame.pack(fill=tk.X, padx=12, pady=(4, 2))

        tk.Button(
            sel_frame,
            text="Seleccionar todas",
            font=(self.font_family, self.font_size - 1),
            command=lambda: self.listbox.select_set(0, tk.END),
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            sel_frame,
            text="Deseleccionar",
            font=(self.font_family, self.font_size - 1),
            command=lambda: self.listbox.selection_clear(0, tk.END),
        ).pack(side=tk.LEFT)

        # Barra de acciones principales
        btn_frame = tk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=12, pady=(6, 12))

        tk.Button(
            btn_frame,
            text="Abrir / Recuperar",
            font=(self.font_family, self.font_size),
            command=self._restore_selected,
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            btn_frame,
            text="Eliminar seleccionadas",
            font=(self.font_family, self.font_size, "bold"),
            bg="#E53935",
            fg="white",
            activebackground="#C62828",
            activeforeground="white",
            command=self._delete_selected,
        ).pack(side=tk.LEFT)

        tk.Button(
            btn_frame,
            text="Cerrar",
            font=(self.font_family, self.font_size),
            command=self.destroy,
        ).pack(side=tk.RIGHT)

    def refresh_list(self) -> None:
        """Recarga la lista de notas abiertas y guardadas."""
        self.listbox.delete(0, tk.END)
        self._note_ids.clear()

        notes = self.get_all_notes_callback()
        for note in notes:
            nid = note.get("id")
            if nid is None:
                continue
            status = "Guardada" if note.get("archived", False) else "Abierta"
            title = note.get("title", f"Nota #{nid}")
            preview = note.get("text", "").replace("\n", " ").strip()
            if len(preview) > 35:
                preview = preview[:35] + "..."
            label = f"[{status}] {title}" + (f" — {preview}" if preview else "")
            self.listbox.insert(tk.END, label)
            self._note_ids.append(nid)

    def _get_selected_ids(self) -> List[int]:
        """Devuelve los IDs de las notas seleccionadas en la lista."""
        indices = self.listbox.curselection()
        return [self._note_ids[i] for i in indices if i < len(self._note_ids)]

    def _restore_selected(self) -> None:
        """Abre las notas guardadas seleccionadas."""
        selected_ids = self._get_selected_ids()
        if not selected_ids:
            return
        for nid in selected_ids:
            self.on_restore_callback(nid)
        self.refresh_list()

    def _delete_selected(self) -> None:
        """Elimina definitivamente las notas seleccionadas previa confirmación."""
        selected_ids = self._get_selected_ids()
        if not selected_ids:
            messagebox.showinfo("Administrador de Notas", "Selecciona al menos una nota para eliminar.", parent=self)
            return

        confirm = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Eliminar definitivamente {len(selected_ids)} nota(s) seleccionada(s)? Esta acción no se puede deshacer.",
            parent=self,
        )
        if confirm:
            self.on_delete_multiple_callback(selected_ids)
            if self.winfo_exists():
                self.refresh_list()
