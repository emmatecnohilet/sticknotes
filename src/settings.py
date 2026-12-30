import json
import os
from typing import Any, Dict

class Settings:
    """Clase encargada de gestionar la configuración de la aplicación (config.json)."""
    
    DEFAULT_CONFIG: Dict[str, Any] = {
        "font": "Segoe UI",
        "font_size": 10,
        "default_color": "yellow",
        "default_alpha": 0.95,
        "always_on_top": True,
        "autosave_delay_ms": 300,
        "show_datetime": True
    }

    def __init__(self, filepath: str = "config.json") -> None:
        self.filepath = filepath
        self.config = self.DEFAULT_CONFIG.copy()
        self.load()

    def load(self) -> None:
        """Carga la configuración desde el archivo JSON, creándolo si no existe o está corrupto."""
        if not os.path.exists(self.filepath):
            self.save()
            return

        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    # Actualizar con los valores del archivo, manteniendo valores por defecto si faltan claves
                    for key, val in data.items():
                        self.config[key] = val
                else:
                    self.save()  # Sobrescribir si el formato no es válido
        except (json.JSONDecodeError, IOError):
            self.save()  # Restaurar valores por defecto en caso de corrupción o error de lectura

    def save(self) -> None:
        """Guarda la configuración actual al archivo JSON."""
        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
        except IOError as e:
            print(f"Error guardando configuración: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """Obtiene un valor de configuración."""
        return self.config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Establece un valor de configuración y lo guarda inmediatamente."""
        self.config[key] = value
        self.save()
