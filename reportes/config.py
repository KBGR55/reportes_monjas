"""Rutas de archivos del proyecto.

`PROJECT_ROOT` es la carpeta base para los archivos del programa
(configuración, reportes generados y respaldos).

- En desarrollo se resuelve desde la ubicación de este módulo.
- Como ejecutable (PyInstaller `--onefile`) se usa la carpeta donde está el
  `.exe`, NO la carpeta temporal de extracción (que Windows borra al cerrar).
  Si se usara la temporal, la ruta del Excel recordada y los reportes se
  perderían en cada cierre.

La ruta del Excel de datos es configurable: el usuario puede elegir el
archivo desde la aplicación y la elección se recuerda en
`config_usuario.json`. Si no hay nada guardado (o el archivo ya no existe),
se usa `esquema.xlsx` en la carpeta del programa.
"""
import json
import os
import sys

if getattr(sys, "frozen", False):
    # Ejecutable empaquetado: carpeta donde vive el .exe (persistente).
    PROJECT_ROOT = os.path.dirname(os.path.abspath(sys.executable))
else:
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULT_EXCEL_PATH = os.path.join(PROJECT_ROOT, "esquema.xlsx")
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "reportes_generados")


def _user_data_dir():
    """Carpeta de datos del usuario, siempre escribible.

    Se usa para recordar la configuración (no junto al .exe, porque éste
    puede estar en OneDrive / una carpeta sincronizada o de solo lectura,
    donde el archivo no persiste de forma fiable).
    """
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.join(os.path.expanduser("~"), "Library",
                            "Application Support")
    else:
        base = (os.environ.get("XDG_CONFIG_HOME") or
                os.path.join(os.path.expanduser("~"), ".config"))
    carpeta = os.path.join(base, "GeneradorReportes")
    try:
        os.makedirs(carpeta, exist_ok=True)
        return carpeta
    except OSError:
        return PROJECT_ROOT  # último recurso

# Archivo donde se recuerda el último Excel elegido por el usuario.
_SETTINGS_PATH = os.path.join(_user_data_dir(), "config_usuario.json")


def get_excel_path():
    """Ruta del Excel de datos a usar.

    Devuelve la ruta guardada por el usuario si sigue existiendo en disco;
    de lo contrario, la ubicación por defecto (`esquema.xlsx` junto al
    programa).
    """
    try:
        with open(_SETTINGS_PATH, "r", encoding="utf-8") as f:
            ruta = json.load(f).get("excel_path")
        if ruta and os.path.isfile(ruta):
            return ruta
    except (OSError, ValueError):
        pass
    return DEFAULT_EXCEL_PATH


def set_excel_path(ruta):
    """Recuerda la ruta del Excel elegido por el usuario."""
    with open(_SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump({"excel_path": ruta}, f, ensure_ascii=False, indent=2)


def asset_path(name):
    """Ruta a un recurso empaquetado (logo, íconos) en `reportes/assets`.

    Como ejecutable, los recursos viven en la carpeta temporal de PyInstaller
    (`sys._MEIPASS`); en desarrollo, dentro del proyecto.
    """
    base = getattr(sys, "_MEIPASS", PROJECT_ROOT)
    return os.path.join(base, "reportes", "assets", name)
