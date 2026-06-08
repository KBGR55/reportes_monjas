"""Paleta de colores y configuración de estilos ttk."""
from tkinter import ttk


# Tipografía base (Segoe UI es nativa en Windows; en Linux cae a una similar)
FONT = "Segoe UI"

# Paleta
BG = "#f4f5fb"          # lavanda muy claro
CARD = "#ffffff"
PRIMARY = "#5b54e6"     # indigo vibrante
PRIMARY_DARK = "#463fd0"
PRIMARY_SOFT = "#ecebfb"
TEXT = "#1e2233"        # casi negro azulado
MUTED = "#6b7280"       # gris
BORDER = "#e3e6ef"      # gris azulado claro
SUCCESS = "#0f9d6e"     # verde
ACCENT_BAR = "#5b54e6"
DISABLED = "#a7adba"
HEADING_BG = "#f7f8fc"


def apply_theme():
    """Configura todos los estilos ttk usados por la aplicación.

    Idempotente — se puede llamar más de una vez sin efectos secundarios.
    """
    style = ttk.Style()
    style.theme_use("clam")

    # Base
    style.configure(".", background=BG, foreground=TEXT, font=(FONT, 10))
    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=TEXT)

    # Encabezados
    style.configure("Title.TLabel", font=(FONT, 22, "bold"),
                    background=BG, foreground=TEXT)
    style.configure("Subtitle.TLabel", font=(FONT, 10),
                    background=BG, foreground=MUTED)
    style.configure("Info.TLabel", font=(FONT, 9),
                    background=BG, foreground=MUTED)

    # Pastilla con el Excel en uso (resaltada)
    style.configure("Pill.TLabel", font=(FONT, 9, "bold"),
                    background=PRIMARY_SOFT, foreground=PRIMARY,
                    padding=(10, 4))

    # Sobre tarjeta blanca
    style.configure("Section.TLabel", font=(FONT, 13, "bold"),
                    background=CARD, foreground=TEXT)
    style.configure("Hint.TLabel", font=(FONT, 9),
                    background=CARD, foreground=MUTED)
    style.configure("Form.TLabel", font=(FONT, 10),
                    background=CARD, foreground=TEXT)
    style.configure("Card.TLabel", background=CARD, foreground=TEXT)

    # Inputs
    style.configure("TEntry", fieldbackground=CARD, bordercolor=BORDER,
                    lightcolor=BORDER, darkcolor=BORDER, padding=7)
    style.configure("TCombobox", fieldbackground=CARD, bordercolor=BORDER,
                    lightcolor=BORDER, darkcolor=BORDER, padding=6,
                    arrowsize=15)
    style.map("TCombobox",
              fieldbackground=[("readonly", CARD), ("disabled", "#f8fafc")],
              bordercolor=[("focus", PRIMARY), ("hover", PRIMARY)],
              lightcolor=[("focus", PRIMARY)], darkcolor=[("focus", PRIMARY)])
    style.map("TEntry",
              bordercolor=[("focus", PRIMARY), ("hover", PRIMARY)],
              lightcolor=[("focus", PRIMARY)], darkcolor=[("focus", PRIMARY)])

    # Radiobutton sobre tarjeta
    style.configure("Type.TRadiobutton", background=CARD, foreground=TEXT,
                    font=(FONT, 12), padding=6)
    style.map("Type.TRadiobutton",
              background=[("active", CARD)],
              foreground=[("selected", PRIMARY), ("active", PRIMARY)])

    # Botones
    style.configure("Primary.TButton",
                    background=PRIMARY, foreground="white",
                    font=(FONT, 12, "bold"),
                    padding=(30, 13), borderwidth=0, relief="flat",
                    focuscolor=PRIMARY)
    style.map("Primary.TButton",
              background=[("active", PRIMARY_DARK), ("pressed", PRIMARY_DARK),
                          ("disabled", DISABLED)],
              foreground=[("disabled", "white")])

    style.configure("Secondary.TButton",
                    background=CARD, foreground=PRIMARY,
                    font=(FONT, 10, "bold"),
                    padding=(14, 8), borderwidth=1, relief="flat",
                    bordercolor=BORDER, focuscolor=CARD)
    style.map("Secondary.TButton",
              background=[("active", PRIMARY_SOFT)],
              bordercolor=[("active", PRIMARY)])

    # Menú desplegable del encabezado ("Opciones ▾")
    style.configure("Menu.TMenubutton",
                    background=PRIMARY, foreground="white",
                    font=(FONT, 10, "bold"),
                    padding=(16, 9), borderwidth=0, relief="flat",
                    focuscolor=PRIMARY, arrowsize=14)
    style.map("Menu.TMenubutton",
              background=[("active", PRIMARY_DARK), ("pressed", PRIMARY_DARK)])
    # Quita la flecha nativa del Menubutton (usamos el "▾" del texto).
    style.layout("Menu.TMenubutton", [
        ("Menubutton.border", {"sticky": "nswe", "children": [
            ("Menubutton.padding", {"sticky": "nswe", "children": [
                ("Menubutton.label", {"sticky": ""}),
            ]}),
        ]}),
    ])

    # Pestañas (ventana de ingreso de datos)
    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=0)
    style.configure("TNotebook.Tab", background=BG, foreground=MUTED,
                    font=(FONT, 10, "bold"), padding=(18, 9), borderwidth=0)
    style.map("TNotebook.Tab",
              background=[("selected", CARD)],
              foreground=[("selected", PRIMARY)],
              expand=[("selected", [0, 0, 0, 0])])

    # Treeview
    style.configure("Treeview", background=CARD, fieldbackground=CARD,
                    foreground=TEXT, rowheight=28, borderwidth=0,
                    font=(FONT, 10))
    style.configure("Treeview.Heading", background=HEADING_BG,
                    foreground=TEXT, font=(FONT, 10, "bold"),
                    relief="flat", padding=7)
    style.map("Treeview", background=[("selected", PRIMARY)],
              foreground=[("selected", "white")])

    # Estado
    style.configure("Status.TLabel", background=BG, foreground=SUCCESS,
                    font=(FONT, 10, "bold"))
