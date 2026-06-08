"""Widgets personalizados de la interfaz.

`RoundedButton`: botón con esquinas redondeadas dibujado sobre un Canvas
(ttk no permite esquinas redondeadas). Soporta dos estilos: «primary»
(relleno indigo) y «secondary» (blanco con borde).

El tamaño se calcula midiendo el texto con el propio Canvas (no se usa
`tkinter.font.Font`, que en algunos builds de Tk provoca fallos al medir).
"""
import tkinter as tk

from reportes.ui.theme import (
    PRIMARY, PRIMARY_DARK, PRIMARY_SOFT, CARD, BORDER, BG, FONT)


class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None, kind="primary",
                 radius=16, padx=26, pady=11, bg=None, font=None):
        self.kind = kind
        if kind == "primary":
            self._fill = PRIMARY
            self._fill_hover = PRIMARY_DARK
            self._fg = "white"
            self._outline = PRIMARY
            self._outline_hover = PRIMARY_DARK
        else:  # secondary
            self._fill = CARD
            self._fill_hover = PRIMARY_SOFT
            self._fg = PRIMARY
            self._outline = BORDER
            self._outline_hover = PRIMARY

        self._command = command
        self._radius = radius
        self._text = text
        self._font = font or (FONT, 11, "bold")

        super().__init__(parent, highlightthickness=0, bg=(bg or BG),
                         cursor="hand2", takefocus=0)

        # Medir el texto dibujándolo de forma temporal.
        probe = self.create_text(0, 0, text=text, font=self._font, anchor="nw")
        x1, y1, x2, y2 = self.bbox(probe)
        self.delete(probe)
        self._cw = (x2 - x1) + padx * 2
        self._ch = (y2 - y1) + pady * 2
        self.configure(width=self._cw, height=self._ch)

        self._render(self._fill, self._outline)

        self.bind("<Enter>", lambda e: self._render(self._fill_hover,
                                                    self._outline_hover))
        self.bind("<Leave>", lambda e: self._render(self._fill, self._outline))
        self.bind("<ButtonPress-1>",
                  lambda e: self._render(self._fill_hover, self._outline_hover))
        self.bind("<ButtonRelease-1>", self._on_release)

    def _on_release(self, event):
        inside = 0 <= event.x <= self._cw and 0 <= event.y <= self._ch
        self._render(self._fill_hover if inside else self._fill,
                     self._outline_hover if inside else self._outline)
        if inside and self._command:
            self._command()

    def _render(self, fill, outline):
        self.delete("all")
        self._round_rect(1, 1, self._cw - 1, self._ch - 1, self._radius,
                         fill=fill, outline=outline, width=1)
        self.create_text(self._cw / 2, self._ch / 2, text=self._text,
                         fill=self._fg, font=self._font)

    def _round_rect(self, x1, y1, x2, y2, r, **kwargs):
        r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
        points = [
            x1 + r, y1, x2 - r, y1, x2, y1,
            x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2,
            x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.create_polygon(points, smooth=True, **kwargs)
