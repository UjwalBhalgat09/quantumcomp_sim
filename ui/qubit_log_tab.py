# ui/qubit_log_tab.py  — Real-time per-qubit log table

import tkinter as tk
from tkinter import ttk

from utils.constants import (
    BG, BG2, BG3, BG4, LINE, ACCENT, ACC2, ACC3,
    TEXT, DIM, GREEN, RED, GOLD, EVE,
)
from core.simulation import SimState

_ROW_LIMIT = 300   # max rows kept in scroll canvas


class QubitLogTab(ttk.Frame):
    def __init__(self, nb, sim: SimState):
        super().__init__(nb, style="D.TFrame")
        self.sim = sim
        self._row_count = 0
        sim.on("qubit", lambda r: self.after(0, self._insert, r))
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=BG2)
        hdr.pack(fill="x", padx=6, pady=(6, 0))
        tk.Label(hdr, text="⚡  REAL-TIME QUBIT LOG",
                 bg=BG2, fg=ACCENT,
                 font=("Consolas", 13, "bold")).pack(side="left", padx=8)
        tk.Label(hdr,
                 text="Every qubit travelling through the quantum channel — live.",
                 bg=BG2, fg=DIM,
                 font=("Consolas", 9)).pack(side="left")
        tk.Button(hdr, text="CLEAR",
                  bg=BG4, fg=RED,
                  font=("Consolas", 9, "bold"),
                  relief="flat", bd=0, cursor="hand2",
                  command=self._clear).pack(side="right", padx=8)

        # column headers
        cols_f = tk.Frame(self, bg=BG3)
        cols_f.pack(fill="x", padx=6)
        for lbl, w in [("#", 5), ("State", 7), ("A-Basis", 7), ("B-Basis", 7),
                       ("Match", 6), ("A-Bit", 5), ("B-Bit", 5), ("Eve?", 5), ("Error?", 6)]:
            tk.Label(cols_f, text=lbl, bg=BG3, fg=ACCENT,
                     font=("Consolas", 9, "bold"), width=w,
                     anchor="w").pack(side="left", padx=3)

        # scrollable canvas
        frame = tk.Frame(self, bg=BG)
        frame.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.scrollbar = tk.Scrollbar(frame, orient="vertical", bg=BG3)
        self.scrollbar.pack(side="right", fill="y")
        self.log_canvas = tk.Canvas(frame, bg=BG,
                                    yscrollcommand=self.scrollbar.set,
                                    highlightthickness=0)
        self.log_canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.config(command=self.log_canvas.yview)
        self.log_inner = tk.Frame(self.log_canvas, bg=BG)
        self.log_win   = self.log_canvas.create_window((0, 0), window=self.log_inner,
                                                       anchor="nw")
        self.log_inner.bind("<Configure>", self._on_frame_configure)
        self.log_canvas.bind("<Configure>", self._on_canvas_configure)

    def _on_frame_configure(self, _event=None):
        self.log_canvas.configure(scrollregion=self.log_canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.log_canvas.itemconfig(self.log_win, width=event.width)

    def _insert(self, record: dict):
        self._row_count += 1
        if self._row_count > _ROW_LIMIT:
            # remove oldest row widget to keep memory bounded
            children = self.log_inner.winfo_children()
            if children:
                children[0].destroy()

        match   = record.get("match", False)
        eve_hit = record.get("eve_hit", False)
        error   = record.get("error", False)

        row_bg = BG3 if self._row_count % 2 == 0 else BG
        row = tk.Frame(self.log_inner, bg=row_bg)
        row.pack(fill="x", pady=0)

        def cell(text, color, width):
            tk.Label(row, text=str(text), bg=row_bg, fg=color,
                     font=("Consolas", 9), width=width,
                     anchor="w").pack(side="left", padx=3)

        cell(record.get("idx", "?"),           TEXT,                  5)
        cell(record.get("sym", "?"),           ACCENT,                7)
        cell(record.get("alice_basis", "?"),   GREEN,                 7)
        cell(record.get("bob_basis", "?"),     GOLD,                  7)
        cell("✓" if match   else "✗",          GREEN if match else RED, 6)
        cell(record.get("alice_bit", "?"),     TEXT,                  5)
        cell(record.get("bob_r", "?"),         TEXT,                  5)
        cell("⚡ YES" if eve_hit else "no",    EVE   if eve_hit else DIM, 5)
        cell("ERR"    if error   else "ok",    RED   if error   else GREEN, 6)

        # auto-scroll to bottom
        self.log_canvas.update_idletasks()
        self.log_canvas.yview_moveto(1.0)

    def _clear(self):
        for w in self.log_inner.winfo_children():
            w.destroy()
        self._row_count = 0
