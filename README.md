# StickNotes

Aplicación ligera de notas adhesivas (sticky notes) para escritorio en Windows, desarrollada en Python con Tkinter.

## Características

- Notas flotantes configurables (posición, tamaño, color y transparencia).
- Opción de mantener las notas siempre visibles (*Always on top*).
- Guardado automático periódico y al editar.
- Modo portable en un único ejecutable (`.exe`) sin necesidad de instalar Python.

## Descarga (Windows)

Podés descargar el ejecutable listo para usar desde la sección [**Releases**](https://github.com/emmatecnohilet/sticknotes/releases):

1. Descargá `StickNote.exe` de la última versión publicada.
2. Ejecutalo directamente (no requiere instalación).

## Ejecución desde el código fuente

Requiere **Python 3.10+** con Tkinter incluido.

```bash
git clone https://github.com/emmatecnohilet/sticknotes.git
cd sticknotes
python main.pyw
```

## Compilar ejecutable portable

Para generar tu propio `.exe` con PyInstaller:

```bat
crear_portable.bat
```

El ejecutable se generará en la carpeta `dist/`.

## Licencia

Este proyecto está bajo la licencia MIT. Consultá el archivo [LICENSE](LICENSE) para más información.
