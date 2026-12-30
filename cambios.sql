-- Registro de Cambios: Sticky Notes para Windows 10/11
-- Los cambios más recientes deben agregarse al principio del archivo.

-- Fecha: 30/12/2026 09:42
-- Detalle: Migración completa de la interfaz de Tkinter a PySide6. Permite escribir directamente sobre la imagen de fondo (QTextEdit transparente sobre QPainter), selector independiente de color de fondo del texto ("Color de fondo del texto"), presencia nativa en barra de tareas sin hacks de ctypes, y actualización de requirements.txt y .github/workflows/release.yml para compilar el ejecutable en GitHub Actions.
-- Archivos:
--   cambios.sql
--   requirements.txt
--   .github/workflows/release.yml
--   src/app.py
--   src/note_window.py
--   src/notes_manager.py

-- Fecha: 30/12/2026 09:06
-- Detalle: Inversión de la escala en el submenú Transparencia de NoteWindow: 0% corresponde a completamente sólido (alpha=1.0) y 100% a muy transparente (alpha=0.10 para mantener visibilidad e interacción).
-- Archivos:
--   cambios.sql
--   src/note_window.py

-- Fecha: 29/12/2026 15:18
-- Detalle: Creación del Administrador de Notas (src/notes_manager.py) accesible desde el menú contextual ("Administrador de notas..."). Permite visualizar todas las notas (abiertas y guardadas), seleccionar múltiples con Ctrl/Shift o "Seleccionar todas", recuperar notas guardadas y eliminar varias notas definitivamente de una sola vez.
-- Archivos:
--   cambios.sql
--   src/notes_manager.py
--   src/app.py
--   src/note_window.py

-- Fecha: 29/12/2026 15:16
-- Detalle: Mejora visual para imagen de fondo en NoteWindow: se amplía el margen del editor (padx=24, pady=14) cuando hay imagen activa para que se aprecie claramente, y se agregan avisos claros si falta Pillow para JPG o si ocurre un error al cargar.
-- Archivos:
--   cambios.sql
--   src/note_window.py

-- Fecha: 29/12/2026 15:15
-- Detalle: Soporte para imagen de fondo por nota (modo marco/borde). Se agrega el submenú "Imagen de fondo" (Seleccionar imagen / Quitar imagen) en el menú contextual y persistencia de la ruta en notes.json (bg_image). Compatible con Pillow (JPG/PNG/BMP/WEBP) y fallback nativo de Tkinter (PNG/GIF).
-- Archivos:
--   cambios.sql
--   src/note_window.py

-- Fecha: 29/12/2026 15:11
-- Detalle: Ajuste en _set_appwindow() de NoteWindow: se agrega update_idletasks(), respaldo de hwnd con winfo_id() si GetParent() devuelve 0 y retardo inicial de 100 ms para que aparezca en la barra de tareas desde el primer momento al abrir.
-- Archivos:
--   cambios.sql
--   src/note_window.py

-- Fecha: 29/12/2026 15:10
-- Detalle: Se agrega _set_appwindow() con ctypes (WS_EX_APPWINDOW) y wm_title() en NoteWindow para que cada nota sin bordes aparezca en la barra de tareas de Windows con su título y pueda traerse al frente al hacer clic o usar Alt+Tab.
-- Archivos:
--   cambios.sql
--   src/note_window.py

-- Fecha: 29/12/2026 14:48
-- Detalle: Soporte para títulos editables por nota (doble clic en el título o menú contextual "Renombrar título") y sistema de archivado/recuperación de notas guardadas. Al cerrar con ✕ o Ctrl+W la nota se archiva en notes.json (archived: true) y puede recuperarse desde el submenú "Notas guardadas (Recuperar)" del menú contextual. Se agrega también la opción "Eliminar definitivamente".
-- Archivos:
--   cambios.sql
--   src/app.py
--   src/note_window.py

-- Fecha: 29/12/2026 10:42
-- Detalle: Incorporación de botón Guardar manual (💾) en la barra de título con atajo Ctrl+S y feedback visual temporal (✓), además de guardado automático periódico cada 30 segundos (periodic_autosave_ms = 30000) configurable en config.json.
-- Archivos:
--   cambios.sql
--   config.json
--   src/app.py
--   src/note_window.py

-- Fecha: 29/12/2026 10:39
-- Detalle: Corrección definitiva del botón minimizar en NoteWindow. Se agrega update_idletasks() tras overrideredirect(False), resguardo de geometría antes de minimizar y retardo en el enlace de <Map> validando event.widget y state() == 'normal' para evitar que se restaure inmediatamente.
-- Archivos:
--   cambios.sql
--   src/note_window.py

-- Fecha: 22/07/2026 22:21
-- Detalle: Corrección en note_window.py para asegurar que las variables internas width, height, x e y se sincronicen siempre con la geometría real de la ventana antes de persistir, evitando que al desminimizar se guarde un estado incorrecto (como tamaño 1x1).
-- Archivos:
--   cambios.sql
--   src/note_window.py

-- Fecha: 22/07/2026 19:22
-- Detalle: Corrección del comportamiento del botón de minimizar. Las ventanas con overrideredirect(True) no se minimizan correctamente con self.state('iconic') en todas las versiones de Windows, por lo que se implementa una retirada temporal de la redirección para permitir el minimizado al SO.
-- Archivos:
--   cambios.sql
--   src/note_window.py

-- Fecha: 22/07/2026 12:23
-- Detalle: Configuración e instrucciones para ocultar la consola de comandos en ejecución mediante el uso del intérprete pythonw y renombrado de main.py a main.pyw.
-- Archivos:
--   cambios.sql
--   main.pyw

-- Fecha: 22/07/2026 11:05
-- Detalle: Implementación de barra de título personalizada en NoteWindow con botones de Minimizar, Maximizar/Restaurar, Cerrar y tilde interactivo de Always on Top. Arrastre restringido exclusivamente a la barra de título.
-- Archivos:
--   cambios.sql
--   src/note_window.py

-- Fecha: 22/07/2026 10:52
-- Detalle: Creación de la estructura del proyecto e implementación de las clases Settings, Storage, NoteWindow y App.
-- Archivos:
--   cambios.sql
--   src/settings.py
--   src/storage.py
--   src/note_window.py
--   src/app.py
--   main.py
