"""Rutas de archivos del proyecto.

`PROJECT_ROOT` se resuelve desde la ubicación de este módulo, dos niveles
arriba (`reportes/config.py` → `reportes/` → raíz del proyecto).

La ruta del Excel de datos es configurable: el usuario puede elegir el
archivo desde la aplicación y la elección se recuerda en
`config_usuario.json`. Si no hay nada guardado (o el archivo ya no existe),
se usa `esquema.xlsx` en la carpeta del programa.
"""
import json
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_EXCEL_PATH = os.path.join(PROJECT_ROOT, "esquema.xlsx")
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "reportes_generados")

# Archivo donde se recuerda el último Excel elegido por el usuario.
_SETTINGS_PATH = os.path.join(PROJECT_ROOT, "config_usuario.json")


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
