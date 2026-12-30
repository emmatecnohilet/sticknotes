import json
import os
import shutil
import time
from typing import Any, Dict, List

class Storage:
    """Clase encargada de la persistencia de las notas (notes.json) con soporte de copias de seguridad."""
    
    def __init__(self, filepath: str = "notes.json", backup_interval_seconds: float = 300) -> None:
        self.filepath = filepath
        self.backup_filepath = filepath.replace(".json", ".bak.json")
        self.temp_filepath = filepath.replace(".json", ".tmp.json")
        self.backup_interval_seconds = backup_interval_seconds
        self.last_backup_time = time.time()
        
    def load_notes(self) -> List[Dict[str, Any]]:
        """Carga las notas desde el JSON principal, recurriendo al backup en caso de corrupción."""
        notes = self._read_file(self.filepath)
        if notes is None:
            print("Detectada corrupción o ausencia en archivo principal. Intentando recuperar desde el backup...")
            notes = self._read_file(self.backup_filepath)
            if notes is None:
                print("No se pudo leer tampoco el backup. Inicializando base de datos de notas vacía.")
                return []
            else:
                # Restaurar el archivo principal con los datos del backup
                self.save_notes(notes, force_backup=True)
        return notes

    def _read_file(self, path: str) -> Any:
        """Intenta leer y parsear un archivo JSON. Retorna la lista de notas o None si falla."""
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    return []
                data = json.loads(content)
                if isinstance(data, dict) and "notes" in data and isinstance(data["notes"], list):
                    return data["notes"]
        except (json.JSONDecodeError, IOError, KeyError) as e:
            print(f"Error leyendo {path}: {e}")
        return None

    def save_notes(self, notes: List[Dict[str, Any]], force_backup: bool = False) -> None:
        """Guarda la lista de notas en el archivo JSON usando un proceso atómico."""
        data = {"notes": notes}
        
        try:
            # Escritura atómica mediante un archivo temporal
            with open(self.temp_filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            
            # Reemplazar de forma segura
            if os.path.exists(self.filepath):
                os.replace(self.temp_filepath, self.filepath)
            else:
                os.rename(self.temp_filepath, self.filepath)
            
            # Manejo del backup automático
            current_time = time.time()
            if force_backup or (current_time - self.last_backup_time >= self.backup_interval_seconds):
                shutil.copy2(self.filepath, self.backup_filepath)
                self.last_backup_time = current_time
                
        except IOError as e:
            print(f"Error escribiendo notas a disco: {e}")
            if os.path.exists(self.temp_filepath):
                try:
                    os.remove(self.temp_filepath)
                except IOError:
                    pass
