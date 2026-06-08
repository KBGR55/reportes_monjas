"""Actualización automática del ejecutable desde GitHub Releases.

Al abrir, la aplicación consulta la última *release* publicada en el
repositorio público y, si hay una versión más nueva que la instalada,
ofrece descargarla y reemplazar el `.exe` en el mismo lugar (sin dejar
copias viejas).

Todo está pensado para fallar en silencio: si no hay internet o GitHub no
responde, la app sigue funcionando normalmente.
"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.request

from reportes.version import APP_VERSION, GITHUB_REPO

_API_LATEST = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
_ASSET_NAME = "GeneradorReportes.exe"
_TIMEOUT = 8  # segundos


def _version_tuple(texto):
    """'v1.2.3' -> (1, 2, 3); tolera formatos raros devolviendo (0,)."""
    limpio = (texto or "").strip().lstrip("vV")
    partes = []
    for trozo in limpio.split("."):
        num = "".join(ch for ch in trozo if ch.isdigit())
        partes.append(int(num) if num else 0)
    return tuple(partes) or (0,)


def is_newer(latest, current):
    """True si `latest` es una versión posterior a `current`."""
    return _version_tuple(latest) > _version_tuple(current)


def is_frozen():
    """True si corre como ejecutable empaquetado (PyInstaller)."""
    return getattr(sys, "frozen", False)


def get_latest_release():
    """Consulta la última release. Devuelve dict o None ante cualquier error.

    Returns:
        {"version": "1.2.0", "url": "https://.../GeneradorReportes.exe"} | None
    """
    try:
        req = urllib.request.Request(
            _API_LATEST,
            headers={"Accept": "application/vnd.github+json",
                     "User-Agent": "GeneradorReportes-Updater"},
        )
        with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
            data = json.load(resp)
    except Exception:
        return None

    tag = data.get("tag_name")
    if not tag:
        return None

    url = None
    for asset in data.get("assets", []):
        if asset.get("name") == _ASSET_NAME:
            url = asset.get("browser_download_url")
            break

    return {"version": tag, "url": url}


def check_for_update():
    """Devuelve la release nueva si la hay (y trae .exe), si no None."""
    release = get_latest_release()
    if not release or not release.get("url"):
        return None
    if is_newer(release["version"], APP_VERSION):
        return release
    return None


def _download(url, destino):
    """Descarga `url` a la ruta `destino`."""
    req = urllib.request.Request(
        url, headers={"User-Agent": "GeneradorReportes-Updater"})
    with urllib.request.urlopen(req, timeout=60) as resp, \
            open(destino, "wb") as f:
        while True:
            trozo = resp.read(65536)
            if not trozo:
                break
            f.write(trozo)


def download_and_replace(url):
    """Descarga la versión nueva y reemplaza el ejecutable en su lugar.

    Solo tiene sentido cuando corre como `.exe` (frozen) en Windows: deja un
    pequeño script .bat que espera a que el programa cierre, sustituye el
    archivo y vuelve a abrirlo. Devuelve True si lanzó la actualización.
    """
    if not is_frozen():
        return False

    exe_actual = sys.executable
    carpeta = os.path.dirname(exe_actual)
    nombre = os.path.basename(exe_actual)
    exe_nuevo = os.path.join(carpeta, "GeneradorReportes_nuevo.exe")

    _download(url, exe_nuevo)

    bat = os.path.join(tempfile.gettempdir(), "actualizar_generador.bat")
    contenido = (
        "@echo off\r\n"
        "timeout /t 2 /nobreak >nul\r\n"
        ":wait\r\n"
        f'tasklist /fi "imagename eq {nombre}" | find /i "{nombre}" >nul\r\n'
        "if not errorlevel 1 (\r\n"
        "  timeout /t 1 /nobreak >nul\r\n"
        "  goto wait\r\n"
        ")\r\n"
        f'move /y "{exe_nuevo}" "{exe_actual}" >nul\r\n'
        f'start "" "{exe_actual}"\r\n'
        'del "%~f0"\r\n'
    )
    with open(bat, "w", encoding="utf-8") as f:
        f.write(contenido)

    flags = 0x00000008 | 0x00000200  # DETACHED_PROCESS | NEW_PROCESS_GROUP
    subprocess.Popen(["cmd", "/c", bat], creationflags=flags, close_fds=True)
    return True
