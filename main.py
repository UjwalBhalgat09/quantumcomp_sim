#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║       QUANTUM COMPUTING: SECURING THE FUTURE TODAY  —  v6.0               ║
║       BB84 QKD Simulator · Real-Time Analytics · Bloch Sphere              ║
║                                                                            ║
║  Install : pip install qiskit qiskit-aer numpy matplotlib                 ║
║  Run     : python main.py                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("TkAgg")

from utils.constants import BG, BG2, BG3, BG4, BG5, LINE, ACCENT, ACC2, TEXT, DIM
from core.simulation import SimState
from core.logger import log
from ui.channel_tab   import ChannelTab
from ui.bloch_tab     import BlochTab
from ui.analytics_tab import AnalyticsTab
from ui.qubit_log_tab import QubitLogTab


def _apply_theme(root: tk.Tk):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TNotebook",       background=BG2, borderwidth=0)
    style.configure("TNotebook.Tab",
                    background=BG4, foreground=DIM,
                    font=("Consolas", 10, "bold"),
                    padding=[14, 6])
    style.map("TNotebook.Tab",
              background=[("selected", BG5)],
              foreground=[("selected", ACCENT)])
    style.configure("D.TFrame", background=BG)


def build_ui(root: tk.Tk, sim: SimState):
    root.title("Quantum Computing: Securing the Future Today  —  BB84 QKD Simulator")
    root.geometry("1420x860")
    root.minsize(1100, 700)
    root.configure(bg=BG)
    _apply_theme(root)

    # ── header bar ──────────────────────────────────────────────────────────
    hdr = tk.Frame(root, bg=BG2, height=52)
    hdr.pack(fill="x", side="top")
    hdr.pack_propagate(False)

    tk.Label(hdr,
             text="⚛  QUANTUM COMPUTING: SECURING THE FUTURE TODAY",
             bg=BG2, fg=ACCENT,
             font=("Consolas", 14, "bold")).pack(side="left", padx=16, pady=10)
    tk.Label(hdr,
             text="BB84 QKD Simulator  ·  Qiskit / NumPy Backend",
             bg=BG2, fg=DIM,
             font=("Consolas", 9)).pack(side="left", padx=4)

    # version badge
    tk.Label(hdr, text="v6.0", bg=BG4, fg=ACC2,
             font=("Consolas", 9, "bold"), padx=6, pady=2).pack(side="right", padx=16)

    # ── notebook ────────────────────────────────────────────────────────────
    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True, padx=4, pady=(0, 4))

    tab_defs = [
        ("⚛  Quantum Channel", ChannelTab),
        ("🌐  Bloch Sphere",    BlochTab),
        ("📊  Analytics",       AnalyticsTab),
        ("📋  Qubit Log",       QubitLogTab),
    ]
    for label, TabClass in tab_defs:
        tab = TabClass(nb, sim)
        nb.add(tab, text=label)

    return nb


def main():
    log("INFO", "=" * 55)
    log("INFO", "Quantum Computing: Securing the Future Today  v6.0")
    log("INFO", "BB84 QKD Simulator starting…")
    log("INFO", "=" * 55)

    sim  = SimState()
    root = tk.Tk()
    build_ui(root, sim)
    root.mainloop()


if __name__ == "__main__":
    main()
