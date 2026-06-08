"""Ventana «Reportes generados»."""
import os
import sys
import datetime
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox

from reportes.config import OUTPUT_DIR
from reportes.ui.theme import (
    BG, CARD, BORDER, MUTED, ACCENT_BAR, HEADING_BG, FONT)
from reportes.ui.widgets import RoundedButton


def _open_path(path):
    """Abre un archivo o carpeta con el visor del sistema."""
    try:
        if sys.platform == "linux":
            subprocess.Popen(["xdg-open", path])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        elif sys.platform == "win32":
            os.startfile(path)
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo abrir:\n{e}")


def _classify(fname):
    if fname.startswith("Acta"):
        return "📋  Acta de Examen"
    if fname.startswith(("Analitico", "Analítico")):
        return "🎓  Analítico"
    return "Otro"


def _friendly_name(fname):
    """Convierte el nombre de archivo técnico en un título legible.

    'Acta_Examen_Pastoral de la catequesis_2026_II.docx'
        -> 'Pastoral de la catequesis · 2026 II'
    'Analitico_Maria_Imago_Bonitatis_Dei.docx'
        -> 'Maria Imago Bonitatis Dei'
    """
    base = os.path.splitext(fname)[0]
    for pref in ("Acta_Examen_", "Acta_", "Analitico_", "Analítico_"):
        if base.startswith(pref):
            base = base[len(pref):]
            break
    base = base.replace("_", " ").strip()
    return base or fname


def open_reports_viewer(parent):
    """Abre la ventana modal con la lista de reportes generados."""
    win = tk.Toplevel(parent)
    win.title("Reportes generados")
    win.geometry("780x520")
    win.minsize(720, 460)
    win.configure(bg=BG)
    win.transient(parent)

    tk.Frame(win, bg=ACCENT_BAR, height=4).pack(fill="x", side="top")

    head = ttk.Frame(win)
    head.pack(fill="x", padx=24, pady=(16, 6))
    ttk.Label(head, text="Reportes generados",
              style="Title.TLabel").pack(anchor="w")
    subtitle_var = tk.StringVar(value="")
    ttk.Label(head, textvariable=subtitle_var,
              style="Subtitle.TLabel").pack(anchor="w", pady=(2, 0))

    tk.Frame(win, height=1, bg=BORDER).pack(fill="x", padx=24, pady=(10, 12))

    card = tk.Frame(win, bg=CARD,
                    highlightbackground=BORDER, highlightthickness=1, bd=0)
    card.pack(padx=24, pady=(0, 12), fill="both", expand=True)

    list_wrap = tk.Frame(card, bg=CARD)
    list_wrap.pack(padx=12, pady=12, fill="both", expand=True)

    cols = ("nombre", "tipo", "fecha", "tamano")
    tree = ttk.Treeview(list_wrap, columns=cols, show="headings", height=10)
    tree.heading("nombre", text="Nombre")
    tree.heading("tipo", text="Tipo")
    tree.heading("fecha", text="Modificado")
    tree.heading("tamano", text="Tamaño")
    tree.column("nombre", width=330, anchor="w")
    tree.column("tipo", width=160, anchor="w")
    tree.column("fecha", width=140, anchor="w")
    tree.column("tamano", width=80, anchor="e")

    tree.tag_configure("par", background=CARD)
    tree.tag_configure("impar", background=HEADING_BG)

    sb = ttk.Scrollbar(list_wrap, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")

    empty_var = tk.StringVar(value="")
    empty_lbl = tk.Label(card, textvariable=empty_var, bg=CARD, fg=MUTED,
                         font=(FONT, 11, "italic"))

    def populate():
        for item in tree.get_children():
            tree.delete(item)
        empty_lbl.pack_forget()

        archivos = []
        if os.path.isdir(OUTPUT_DIR):
            archivos = [f for f in os.listdir(OUTPUT_DIR)
                        if os.path.isfile(os.path.join(OUTPUT_DIR, f))]
            archivos.sort(
                key=lambda f: os.path.getmtime(os.path.join(OUTPUT_DIR, f)),
                reverse=True,
            )

        if not archivos:
            subtitle_var.set("Aún no has generado reportes")
            empty_var.set("Aquí aparecerán los reportes que generes.")
            empty_lbl.pack(pady=(0, 14))
            return

        plural = "reporte" if len(archivos) == 1 else "reportes"
        subtitle_var.set(f"{len(archivos)} {plural}  ·  doble clic para abrir")

        for i, fname in enumerate(archivos):
            fpath = os.path.join(OUTPUT_DIR, fname)
            mtime = datetime.datetime.fromtimestamp(os.path.getmtime(fpath))
            size_kb = os.path.getsize(fpath) / 1024
            tag = "par" if i % 2 == 0 else "impar"
            tree.insert("", "end", iid=fname, tags=(tag,), values=(
                _friendly_name(fname), _classify(fname),
                mtime.strftime("%d/%m/%Y %H:%M"),
                f"{size_kb:.0f} KB",
            ))

    def _selected_fname():
        sel = tree.selection()
        return sel[0] if sel else None

    def open_selected(_event=None):
        fname = _selected_fname()
        if fname:
            _open_path(os.path.join(OUTPUT_DIR, fname))

    def open_folder():
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        _open_path(OUTPUT_DIR)

    def delete_selected():
        fname = _selected_fname()
        if not fname:
            return
        if not messagebox.askyesno(
                "Eliminar reporte",
                f"¿Eliminar definitivamente «{_friendly_name(fname)}»?",
                parent=win):
            return
        try:
            os.remove(os.path.join(OUTPUT_DIR, fname))
            populate()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo eliminar:\n{e}")

    tree.bind("<Double-1>", open_selected)
    tree.bind("<Return>", open_selected)

    btns = tk.Frame(win, bg=BG)
    btns.pack(fill="x", padx=24, pady=(0, 18))
    RoundedButton(btns, "Abrir", command=open_selected, kind="primary",
                  bg=BG).pack(side="left")
    RoundedButton(btns, "Abrir carpeta", command=open_folder, kind="secondary",
                  bg=BG).pack(side="left", padx=(10, 0))
    RoundedButton(btns, "Refrescar", command=populate, kind="secondary",
                  bg=BG).pack(side="left", padx=(10, 0))
    RoundedButton(btns, "Eliminar", command=delete_selected, kind="secondary",
                  bg=BG).pack(side="left", padx=(10, 0))
    RoundedButton(btns, "Cerrar", command=win.destroy, kind="secondary",
                  bg=BG).pack(side="right")

    populate()
