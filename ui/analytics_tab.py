# ui/analytics_tab.py  — Session analytics & statistics tab

import numpy as np
import tkinter as tk
from tkinter import ttk
from collections import Counter
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from utils.constants import (
    BG, BG2, BG3, LINE, ACCENT, ACC2, ACC3, TEXT, DIM,
    GREEN, RED, GOLD, EVE, SEC,
)
from core.simulation import SimState


class AnalyticsTab(ttk.Frame):
    def __init__(self, nb, sim: SimState):
        super().__init__(nb, style="D.TFrame")
        self.sim = sim
        sim.on("analytics", lambda: self.after(0, self._draw))
        sim.on("qubit",     lambda r: self.after(0, self._draw))
        self._build()

    def _build(self):
        self.fig = plt.Figure(figsize=(13.5, 7.5), facecolor=BG)
        gs = gridspec.GridSpec(
            2, 3, figure=self.fig,
            left=0.06, right=0.97, top=0.94, bottom=0.08,
            hspace=0.45, wspace=0.38,
        )
        self.ax_qber = self.fig.add_subplot(gs[0, :2])
        self.ax_pie  = self.fig.add_subplot(gs[0, 2])
        self.ax_bar  = self.fig.add_subplot(gs[1, :2])
        self.ax_log  = self.fig.add_subplot(gs[1, 2])
        self.cv = FigureCanvasTkAgg(self.fig, master=self)
        self.cv.get_tk_widget().pack(fill="both", expand=True, padx=4, pady=4)
        self._draw()

    def _draw(self):
        sessions = list(self.sim.session_log)

        # ── QBER per session ─────────────────────────────────────────
        ax = self.ax_qber; ax.cla(); ax.set_facecolor(BG)
        if sessions:
            xs   = list(range(1, len(sessions) + 1))
            qs   = [s["qber"] for s in sessions]
            cols = [SEC.get(s["security"], TEXT) for s in sessions]
            ax.bar(xs, qs, color=cols, edgecolor=BG3, linewidth=0.8)
            ax.axhline(0.05, color=GREEN, lw=1.2, ls="--", alpha=0.7, label="5% (secure)")
            ax.axhline(0.15, color=RED,   lw=1.2, ls="--", alpha=0.7, label="15% (attack)")
            ax.legend(facecolor=BG2, edgecolor=LINE, labelcolor=DIM, fontsize=8)
        ax.set_ylim(0, 0.35)
        ax.set_facecolor(BG); ax.tick_params(colors=DIM, labelsize=9)
        for sp in ax.spines.values(): sp.set_color(LINE)
        ax.set_title("QBER per Session", color=TEXT, fontsize=10,
                     fontfamily="monospace", pad=4)
        ax.set_xlabel("Session #", color=DIM, fontsize=9, fontfamily="monospace")
        ax.set_ylabel("QBER",      color=DIM, fontsize=9, fontfamily="monospace")

        # ── Security pie ─────────────────────────────────────────────
        ax2 = self.ax_pie; ax2.cla(); ax2.set_facecolor(BG)
        if sessions:
            counts   = Counter(s["security"] for s in sessions)
            lbls     = list(counts.keys())
            vals     = list(counts.values())
            pie_cols = [SEC.get(l, DIM) for l in lbls]
            _, _, autotexts = ax2.pie(
                vals, labels=lbls, colors=pie_cols,
                autopct="%1.0f%%", startangle=90,
                textprops={"color": TEXT, "fontsize": 9, "fontfamily": "monospace"},
            )
            for at in autotexts: at.set_color(BG)
        ax2.set_title("Security Distribution", color=TEXT, fontsize=10,
                      fontfamily="monospace", pad=4)

        # ── Grouped bars ─────────────────────────────────────────────
        ax3 = self.ax_bar; ax3.cla(); ax3.set_facecolor(BG)
        if sessions:
            n  = len(sessions)
            xs = np.arange(n)
            w  = 0.2
            ax3.bar(xs - 1.5 * w, [s["n_sent"]   for s in sessions], w, color=DIM,    label="Sent")
            ax3.bar(xs - 0.5 * w, [s["n_sifted"] for s in sessions], w, color=ACCENT, label="Sifted")
            ax3.bar(xs + 0.5 * w, [s["key_len"]  for s in sessions], w, color=GREEN,  label="Key bits")
            ax3.bar(xs + 1.5 * w, [s["n_eve"]    for s in sessions], w, color=EVE,    label="Intercepted")
            ax3.set_xticks(xs)
            ax3.set_xticklabels([str(i + 1) for i in range(n)], color=DIM)
            ax3.legend(facecolor=BG2, edgecolor=LINE, labelcolor=DIM, fontsize=8)
        ax3.set_facecolor(BG); ax3.tick_params(colors=DIM, labelsize=9)
        for sp in ax3.spines.values(): sp.set_color(LINE)
        ax3.set_title("Session Comparison", color=TEXT, fontsize=10,
                      fontfamily="monospace", pad=4)
        ax3.set_xlabel("Session #", color=DIM, fontsize=9, fontfamily="monospace")

        # ── Global stats ─────────────────────────────────────────────
        ax4 = self.ax_log; ax4.cla(); ax4.set_facecolor(BG); ax4.axis("off")
        rows = [
            ("Total Qubits Sent", str(self.sim.total_sent),    TEXT),
            ("Total Sifted",      str(self.sim.total_sifted),  ACCENT),
            ("Total Errors",      str(self.sim.total_errors),  RED),
            ("Total Intercepted", str(self.sim.total_eve),     EVE),
            ("Global QBER",       f"{self.sim.global_qber:.3f}", GOLD),
            ("Sessions",          str(len(sessions)),          DIM),
        ]
        for i, (k, v, c) in enumerate(rows):
            y = 1 - (i + 0.5) / len(rows)
            ax4.text(0.02, y, k, color=DIM, fontsize=10, fontfamily="monospace",
                     transform=ax4.transAxes)
            ax4.text(0.98, y, v, color=c, fontsize=11, fontfamily="monospace",
                     transform=ax4.transAxes, ha="right", fontweight="bold")
        ax4.set_title("Global Statistics", color=TEXT, fontsize=10,
                      fontfamily="monospace", pad=4)
        for sp in ax4.spines.values(): sp.set_color(LINE)

        self.cv.draw_idle()
