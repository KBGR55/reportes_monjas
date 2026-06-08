"""Ventana principal del Generador de Reportes."""
import os
import sys
import datetime
import subprocess
import traceback
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from reportes.config import (
    get_excel_path, set_excel_path, PROJECT_ROOT, asset_path)
from reportes.core.updater import (
    check_for_update, download_and_replace, is_frozen)
from reportes.core import (
    generate_acta_examen,
    generate_analitico,
    load_excel_data,
)
from reportes.core.docx_helpers import format_date
from reportes.ui.data_entry import open_data_entry
from reportes.ui.theme import (
    apply_theme, BG, CARD, BORDER, ACCENT_BAR, PRIMARY, PRIMARY_SOFT, TEXT,
    FONT)
from reportes.ui.widgets import RoundedButton
from reportes.ui.viewer import open_reports_viewer


class _NoExcelSelected(Exception):
    """El usuario cerró el diálogo sin elegir un archivo Excel."""


def _fecha_a_date(valor):
    """Convierte una fecha (datetime/date/str) a datetime.date, o None.

    Permite comparar la fecha elegida en el formulario con la guardada en el
    Excel sin importar si viene como texto o como fecha.
    """
    if isinstance(valor, datetime.datetime):
        return valor.date()
    if isinstance(valor, datetime.date):
        return valor
    if isinstance(valor, str):
        texto = valor.strip()
        for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y"):
            try:
                return datetime.datetime.strptime(texto, fmt).date()
            except ValueError:
                continue
    return None


class ReportGeneratorApp:
    def __init__(self, root):
        self.root = root
        self.root.title(
            "Generador de Reportes - Estudiantado Santa Mariana de Jesús")
        self.root.geometry("800x780")
        self.root.minsize(760, 720)
        self.root.configure(bg=BG)
        self._set_window_icon()

        try:
            self._ensure_excel_available()
            self._load_data_and_lists()
        except _NoExcelSelected:
            # El usuario cerró el diálogo sin elegir archivo.
            self.root.destroy()
            sys.exit(0)
        except Exception as e:
            messagebox.showerror(
                "Error",
                f"No se pudo leer el archivo Excel:\n{e}")
            sys.exit(1)

        apply_theme()
        self.build_ui()

        # Revisa si hay una versión nueva (en segundo plano, sin molestar).
        self.root.after(1500, self._check_updates_async)

    def _set_window_icon(self):
        """Asigna el logo como ícono de la ventana (y barra de tareas)."""
        try:
            self._icon_png = tk.PhotoImage(file=asset_path("logo_64.png"))
            self.root.iconphoto(True, self._icon_png)
        except Exception:
            pass
        try:
            if sys.platform == "win32":
                self.root.iconbitmap(asset_path("logo.ico"))
        except Exception:
            pass

    def _load_header_logo(self):
        """Carga el logo pequeño del encabezado (o None si no está)."""
        try:
            return tk.PhotoImage(file=asset_path("logo_48.png"))
        except Exception:
            return None

    def _ensure_excel_available(self):
        """Si no se encuentra el Excel de datos, pide elegirlo al usuario."""
        if os.path.isfile(get_excel_path()):
            return
        messagebox.showwarning(
            "Seleccione el archivo Excel",
            "No se encontró el archivo de datos.\n\n"
            "Por favor seleccione el archivo Excel (esquema.xlsx) "
            "con las notas y alumnas.")
        if not self._pick_excel():
            raise _NoExcelSelected()

    def _pick_excel(self):
        """Abre el diálogo para elegir el Excel y lo recuerda.

        Devuelve True si se eligió un archivo, False si se canceló.
        """
        actual = get_excel_path()
        initial = (os.path.dirname(actual)
                   if os.path.isfile(actual) else PROJECT_ROOT)
        ruta = filedialog.askopenfilename(
            title="Seleccione el archivo Excel de datos",
            initialdir=initial,
            filetypes=[("Archivos Excel", "*.xlsx"), ("Todos", "*.*")])
        if not ruta:
            return False
        set_excel_path(ruta)
        return True

    def _change_excel(self):
        """Permite cambiar el Excel en uso y recarga los datos."""
        if not self._pick_excel():
            return
        try:
            self._load_data_and_lists()
        except Exception as e:
            messagebox.showerror(
                "Error", f"No se pudo leer el archivo Excel:\n{e}")
            return
        self._sync_combos_and_info()
        messagebox.showinfo(
            "Excel actualizado",
            f"Ahora se usará:\n{get_excel_path()}")

    # ----------------------------------------------------- Actualizaciones
    def _check_updates_async(self):
        """Consulta GitHub en un hilo aparte y, si hay versión nueva, avisa."""
        def worker():
            try:
                release = check_for_update()
            except Exception:
                release = None
            if release:
                self.root.after(0, lambda: self._prompt_update(release))

        threading.Thread(target=worker, daemon=True).start()

    def _prompt_update(self, release):
        ver = release.get("version", "")
        if not is_frozen():
            messagebox.showinfo(
                "Actualización disponible",
                f"Hay una versión nueva ({ver}) publicada en GitHub.")
            return

        if not messagebox.askyesno(
                "Actualización disponible",
                f"Hay una versión nueva ({ver}).\n\n"
                "¿Desea actualizar ahora? El programa se cerrará un momento "
                "y se volverá a abrir actualizado."):
            return

        try:
            if download_and_replace(release["url"]):
                messagebox.showinfo(
                    "Actualizando",
                    "La nueva versión se descargó.\n"
                    "El programa se cerrará y se abrirá solo en unos segundos.")
                self.root.destroy()
                sys.exit(0)
        except Exception as e:
            messagebox.showerror(
                "Error", f"No se pudo actualizar automáticamente:\n{e}")

    def _load_data_and_lists(self):
        """Lee el Excel y recalcula las listas únicas para los combos."""
        self.notas, self.datos, self.profesores, self.plan = load_excel_data()

        materias = {n["materia"] for n in self.notas if n["materia"]}
        materias.update(m["materia"] for m in self.plan if m["materia"])
        self.materias_unicas = sorted(materias)

        alumnas = {n["alumna"] for n in self.notas if n["alumna"]}
        for d in self.datos:
            if d["nombre_religioso"]:
                alumnas.add(d["nombre_religioso"])
        self.alumnas_unicas = sorted(alumnas)

        self.profesores_unicos = sorted({n["profesor"] for n in self.notas
                                         if n["profesor"]})

    def _refresh_data_lists(self):
        """Recarga datos del Excel y actualiza los combos en pantalla.

        Se invoca tras guardar nuevos registros desde la ventana de carga.
        """
        try:
            self._load_data_and_lists()
        except Exception as e:
            messagebox.showerror("Error",
                                 f"No se pudo recargar el archivo Excel:\n{e}")
            return
        self._sync_combos_and_info()

    def _info_text(self):
        return (
            f"Excel: {os.path.basename(get_excel_path())}  ·  "
            f"{len(self.notas)} notas  ·  "
            f"{len(self.datos)} alumnas  ·  "
            f"{len(self.plan)} materias en plan"
        )

    def _excel_label_text(self):
        return f"📄  Archivo en uso:  {os.path.basename(get_excel_path())}"

    def _sync_combos_and_info(self):
        """Refleja los datos recién cargados en los combos y el pie."""
        if hasattr(self, "acta_materia"):
            self.acta_materia["values"] = self.materias_unicas
            self.acta_profesor["values"] = (self.profesores_unicos +
                                            self.profesores)
            self.analitico_alumna["values"] = self.alumnas_unicas

        if hasattr(self, "info_var"):
            self.info_var.set(self._info_text())

        if hasattr(self, "excel_var"):
            self.excel_var.set(self._excel_label_text())

    # ------------------------------------------------------------------ UI
    def build_ui(self):
        # Barra de acento
        tk.Frame(self.root, bg=ACCENT_BAR, height=4).pack(fill="x", side="top")

        # Header con título y botón "Ver reportes"
        header = ttk.Frame(self.root)
        header.pack(fill="x", padx=28, pady=(18, 4))

        self._header_logo = self._load_header_logo()
        if self._header_logo is not None:
            tk.Label(header, image=self._header_logo, bg=BG).pack(
                side="left", anchor="n", padx=(0, 14))

        header_left = ttk.Frame(header)
        header_left.pack(side="left", anchor="w")
        ttk.Label(header_left, text="Generador de Reportes",
                  style="Title.TLabel").pack(anchor="w")
        ttk.Label(header_left, text="Estudiantado Santa Mariana de Jesús",
                  style="Subtitle.TLabel").pack(anchor="w", pady=(2, 0))
        self.excel_var = tk.StringVar(value=self._excel_label_text())
        ttk.Label(header_left, textvariable=self.excel_var,
                  style="Pill.TLabel").pack(anchor="w", pady=(8, 0))

        opciones_btn = ttk.Menubutton(header, text="Opciones  ▾",
                                      style="Menu.TMenubutton", cursor="hand2")
        menu = tk.Menu(opciones_btn, tearoff=0, bg=CARD, fg=TEXT,
                       activebackground=PRIMARY_SOFT, activeforeground=PRIMARY,
                       bd=0, relief="flat", font=("Helvetica", 10))
        menu.add_command(
            label="  ✏   Ingresar datos",
            command=lambda: open_data_entry(
                self.root, on_saved=self._refresh_data_lists))
        menu.add_command(label="  📁   Cambiar Excel",
                         command=self._change_excel)
        menu.add_command(
            label="  📂   Ver reportes generados",
            command=lambda: open_reports_viewer(self.root))
        opciones_btn["menu"] = menu
        opciones_btn.pack(side="right", anchor="ne")

        tk.Frame(self.root, height=1, bg=BORDER).pack(
            fill="x", padx=28, pady=(12, 16))

        # Tarjeta selector de tipo
        type_card = self._make_card()
        type_card.pack(padx=28, pady=(0, 14), fill="x")

        type_inner = tk.Frame(type_card, bg=CARD)
        type_inner.pack(padx=20, pady=16, fill="x")

        ttk.Label(type_inner, text="Tipo de reporte",
                  style="Section.TLabel").pack(anchor="w", pady=(0, 10))

        self.report_type = tk.StringVar(value="acta")
        radio_row = tk.Frame(type_inner, bg=CARD)
        radio_row.pack(anchor="w")
        ttk.Radiobutton(radio_row, text="📋  Acta de Examen",
                        variable=self.report_type, value="acta",
                        style="Type.TRadiobutton",
                        command=self.toggle_panels
                        ).pack(side="left", padx=(0, 36))
        ttk.Radiobutton(radio_row, text="🎓  Analítico de Estudios",
                        variable=self.report_type, value="analitico",
                        style="Type.TRadiobutton",
                        command=self.toggle_panels).pack(side="left")

        self._build_acta_card()
        self._build_analitico_card()

        self.status_var = tk.StringVar(value="")
        self.status_label = ttk.Label(self.root, textvariable=self.status_var,
                                      style="Status.TLabel")

        self.generate_btn = RoundedButton(
            self.root, "Generar Reporte", command=self.generate_report,
            kind="primary", bg=BG, radius=20, padx=40, pady=13,
            font=(FONT, 12, "bold"))

        # Footer
        self.info_var = tk.StringVar(value=self._info_text())
        info_bar = ttk.Frame(self.root)
        info_bar.pack(side="bottom", fill="x", padx=28, pady=(0, 14))
        tk.Frame(info_bar, height=1, bg=BORDER).pack(fill="x", pady=(0, 8))
        ttk.Label(info_bar, textvariable=self.info_var,
                  style="Info.TLabel").pack(anchor="w")

        self.toggle_panels()

    def _make_card(self):
        return tk.Frame(self.root, bg=CARD,
                        highlightbackground=BORDER, highlightthickness=1, bd=0)

    def _build_acta_card(self):
        self.acta_frame = self._make_card()
        inner = tk.Frame(self.acta_frame, bg=CARD)
        inner.pack(padx=20, pady=16, fill="x", expand=True)

        ttk.Label(inner, text="Datos del Acta de Examen",
                  style="Section.TLabel").pack(anchor="w", pady=(0, 14))

        form = tk.Frame(inner, bg=CARD)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        def add_label(row, text):
            ttk.Label(form, text=text, style="Form.TLabel").grid(
                row=row, column=0, sticky="w", pady=7, padx=(0, 14))

        self.acta_materia = ttk.Combobox(form, values=self.materias_unicas)
        add_label(0, "Materia")
        self.acta_materia.grid(row=0, column=1, sticky="ew", pady=7)

        self.acta_profesor = ttk.Combobox(
            form, values=self.profesores_unicos + self.profesores)
        add_label(1, "Profesor")
        self.acta_profesor.grid(row=1, column=1, sticky="ew", pady=7)

        self.acta_anio = ttk.Combobox(
            form, values=["2023", "2024", "2025", "2026"], width=14)
        add_label(2, "Año")
        self.acta_anio.grid(row=2, column=1, sticky="w", pady=7)
        self.acta_anio.set("2025")

        self.acta_semestre = ttk.Combobox(form, values=["I", "II"], width=14)
        add_label(3, "Semestre")
        self.acta_semestre.grid(row=3, column=1, sticky="w", pady=7)
        self.acta_semestre.set("I")

        self.acta_fecha = ttk.Entry(form, width=22)
        add_label(4, "Fecha (DD/MM/AAAA)")
        self.acta_fecha.grid(row=4, column=1, sticky="w", pady=7)
        self.acta_fecha.insert(0, datetime.date.today().strftime("%d/%m/%Y"))

    def _build_analitico_card(self):
        self.analitico_frame = self._make_card()
        inner = tk.Frame(self.analitico_frame, bg=CARD)
        inner.pack(padx=20, pady=16, fill="x", expand=True)

        ttk.Label(inner, text="Datos del Analítico de Estudios",
                  style="Section.TLabel").pack(anchor="w", pady=(0, 14))

        form = tk.Frame(inner, bg=CARD)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Alumna", style="Form.TLabel").grid(
            row=0, column=0, sticky="w", pady=7, padx=(0, 14))
        self.analitico_alumna = ttk.Combobox(form, values=self.alumnas_unicas)
        self.analitico_alumna.grid(row=0, column=1, sticky="ew", pady=7)
        if self.alumnas_unicas:
            self.analitico_alumna.set(self.alumnas_unicas[0])

    def toggle_panels(self):
        self.acta_frame.pack_forget()
        self.analitico_frame.pack_forget()
        self.status_label.pack_forget()
        self.generate_btn.pack_forget()

        if self.report_type.get() == "acta":
            self.acta_frame.pack(padx=28, pady=(0, 14), fill="x")
        else:
            self.analitico_frame.pack(padx=28, pady=(0, 14), fill="x")

        self.status_label.pack(padx=28, pady=(4, 0))
        self.generate_btn.pack(pady=(14, 8))

    # -------------------------------------------------------------- Acciones
    def generate_report(self):
        try:
            # Recargamos por si el Excel cambió mientras la app estaba abierta
            self.notas, self.datos, self.profesores, self.plan = load_excel_data()

            if self.report_type.get() == "acta":
                filepath = self._do_generate_acta()
            else:
                filepath = self._do_generate_analitico()

            self.status_var.set(f"Reporte generado: {os.path.basename(filepath)}")
            messagebox.showinfo(
                "Éxito", f"Reporte generado exitosamente!\n\n{filepath}")

            self._open_with_system(filepath)

        except Exception as e:
            messagebox.showerror("Error", f"Error al generar reporte:\n{e}")
            traceback.print_exc()

    def _do_generate_acta(self):
        materia = self.acta_materia.get().strip()
        profesor = self.acta_profesor.get().strip()
        anio = self.acta_anio.get().strip()
        semestre = self.acta_semestre.get().strip()
        fecha_str = self.acta_fecha.get().strip()

        if not materia:
            raise ValueError("Seleccione una materia")
        if not profesor:
            raise ValueError("Seleccione un profesor")

        try:
            parts = fecha_str.split("/")
            fecha = datetime.date(int(parts[2]), int(parts[1]), int(parts[0]))
        except Exception:
            fecha = fecha_str

        materia_norm = materia.strip().lower()
        profesor_norm = profesor.strip().lower()
        fecha_date = _fecha_a_date(fecha)

        def coincide(n):
            if (n["materia"] or "").strip().lower() != materia_norm:
                return False
            if (n["profesor"] or "").strip().lower() != profesor_norm:
                return False
            nota_date = _fecha_a_date(n["fecha"])
            if fecha_date and nota_date:
                return nota_date == fecha_date
            # Si alguna fecha no se pudo interpretar, compara como texto.
            return format_date(n["fecha"]).strip() == format_date(fecha).strip()

        notas_filtradas = [n for n in self.notas if coincide(n)]

        if not notas_filtradas:
            raise ValueError(
                f"No hay notas registradas para «{materia}» con el profesor "
                f"«{profesor}» en la fecha {format_date(fecha)}.\n\n"
                "Verifique que el profesor y la fecha coincidan exactamente "
                "con lo ingresado en el Excel.")

        return generate_acta_examen(materia, profesor, anio, semestre, fecha,
                                    notas_filtradas, self.datos)

    def _do_generate_analitico(self):
        alumna = self.analitico_alumna.get().strip()
        if not alumna:
            raise ValueError("Seleccione una alumna")
        return generate_analitico(alumna, self.notas, self.datos, self.plan)

    @staticmethod
    def _open_with_system(filepath):
        if sys.platform == "linux":
            subprocess.Popen(["xdg-open", filepath])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", filepath])
        elif sys.platform == "win32":
            os.startfile(filepath)


def main():
    """Lanza la aplicación. Punto de entrada del paquete."""
    root = tk.Tk()
    ReportGeneratorApp(root)
    root.mainloop()
