# ui/bloch_tab.py  — Bloch Sphere visualisation tab

import numpy as np
import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

from utils.constants import (
    BG, BG2, BG3, LINE, ACCENT, ACC2, ACC3, TEXT, DIM,
    GREEN, RED, GOLD,
)
from core.quantum import q_bloch, q_label
from core.simulation import SimState


class BlochTab(ttk.Frame):
    def __init__(self, nb, sim: SimState):
        super().__init__(nb, style="D.TFrame")
        self.sim = sim
        sim.on("bloch", self._refresh)
        self._build()

    def _build(self):
        self.fig = plt.Figure(figsize=(13, 7.5), facecolor=BG)
        gs = gridspec.GridSpec(
            2, 3, figure=self.fig,
            left=0.02, right=0.98, top=0.96, bottom=0.04,
            hspace=0.35, wspace=0.30,
        )
        self.ax3d  = self.fig.add_subplot(gs[:, 0], projection="3d")
        self.ax_bar= self.fig.add_subplot(gs[0, 1])
        self.ax_pa = self.fig.add_subplot(gs[0, 2])
        self.ax_pb = self.fig.add_subplot(gs[1, 1])
        self.ax_inf= self.fig.add_subplot(gs[1, 2])

        self.cv = FigureCanvasTkAgg(self.fig, master=self)
        self.cv.get_tk_widget().pack(fill="both", expand=True, padx=4, pady=4)
        self._draw()

    def _refresh(self):
        self.after(0, self._draw)

    def _draw(self):
        sv = self.sim.bloch_state.copy()
        bx, by, bz = q_bloch(sv)
        hist = list(self.sim.bloch_hist)
        a, b = sv[0], sv[1]

        # ── 3D Bloch Sphere ──────────────────────────────────────────
        ax = self.ax3d
        ax.cla()
        ax.set_facecolor(BG)
        ax.patch.set_alpha(0)
        ax.grid(False)
        try:
            for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
                pane.fill = False
                pane.set_edgecolor(LINE)
        except AttributeError:
            pass

        u = np.linspace(0, 2 * np.pi, 30)
        v = np.linspace(0, np.pi, 20)
        xs = np.outer(np.cos(u), np.sin(v))
        ys = np.outer(np.sin(u), np.sin(v))
        zs = np.outer(np.ones_like(u), np.cos(v))
        ax.plot_surface(xs, ys, zs, alpha=0.06, color=ACCENT, zorder=0)
        ax.plot_wireframe(xs, ys, zs, alpha=0.04, color=ACCENT, linewidth=0.5)

        t = np.linspace(0, 2 * np.pi, 60)
        ax.plot(np.cos(t), np.zeros_like(t), np.sin(t), color=LINE, lw=0.8, alpha=0.5)
        ax.plot(np.zeros_like(t), np.cos(t), np.sin(t), color=LINE, lw=0.8, alpha=0.5)

        for label, (xx, yy, zz) in [
            ("|0⟩", (0, 0, 1.25)), ("|1⟩", (0, 0, -1.25)),
            ("|+⟩", (1.25, 0, 0)), ("|−⟩", (-1.25, 0, 0)),
            ("|R⟩", (0, 1.25, 0)), ("|L⟩", (0, -1.25, 0)),
        ]:
            ax.text(xx, yy, zz, label, color=DIM, fontsize=8, ha="center")

        for d, c in [([1.2, 0, 0], ACC3), ([0, 1.2, 0], ACC2), ([0, 0, 1.2], ACCENT)]:
            ax.quiver(0, 0, 0, *d, color=c, alpha=0.5, lw=1.5, arrow_length_ratio=0.12)

        if len(hist) > 1:
            for i in range(1, len(hist)):
                x1, y1, z1 = hist[i - 1]
                x2, y2, z2 = hist[i]
                alpha = 0.15 + 0.6 * (i / len(hist))
                ax.plot([x1, x2], [y1, y2], [z1, z2], color=ACC2, alpha=alpha, lw=1.5)

        ax.quiver(0, 0, 0, bx, by, bz, color=ACCENT, lw=2.5,
                  arrow_length_ratio=0.14, zorder=10)
        ax.scatter([bx], [by], [bz], color=ACCENT, s=60, zorder=11)
        ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.3, 1.3); ax.set_zlim(-1.3, 1.3)
        ax.set_title("Bloch Sphere", color=TEXT, fontsize=10, fontfamily="monospace", pad=2)
        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis.set_ticklabels([])
            axis.line.set_color(LINE)

        # ── Probability bars ─────────────────────────────────────────
        p0, p1 = abs(a) ** 2, abs(b) ** 2
        ax2 = self.ax_bar
        ax2.cla(); ax2.set_facecolor(BG)
        bars = ax2.bar(["P(|0⟩)", "P(|1⟩)"], [p0, p1],
                       color=[GREEN, RED], edgecolor=BG3, linewidth=1.5, width=0.5)
        for bar, val in zip(bars, [p0, p1]):
            ax2.text(bar.get_x() + bar.get_width() / 2, val + 0.02,
                     f"{val:.3f}", color=TEXT, ha="center", va="bottom",
                     fontsize=10, fontweight="bold", fontfamily="monospace")
        ax2.set_ylim(0, 1.15)
        ax2.set_facecolor(BG)
        ax2.tick_params(colors=DIM, labelsize=9)
        for sp in ax2.spines.values(): sp.set_color(LINE)
        ax2.set_title("Born Probabilities", color=TEXT,
                      fontsize=9, fontfamily="monospace", pad=3)

        # ── Phase circles ────────────────────────────────────────────
        th = np.linspace(0, 2 * np.pi, 100)
        for ax_p, amp, col, title in [
            (self.ax_pa, a, GREEN, f"α = {a.real:.3f}+{a.imag:.3f}i"),
            (self.ax_pb, b, RED,   f"β = {b.real:.3f}+{b.imag:.3f}i"),
        ]:
            ax_p.cla(); ax_p.set_facecolor(BG)
            ax_p.plot(np.cos(th), np.sin(th), color=LINE, lw=1)
            ax_p.plot([0, amp.real], [0, amp.imag], color=col, lw=2.5)
            ax_p.scatter([amp.real], [amp.imag], color=col, s=50, zorder=5)
            ax_p.set_xlim(-1.3, 1.3); ax_p.set_ylim(-1.3, 1.3); ax_p.axis("equal")
            ax_p.set_title(title, color=col, fontsize=9,
                           fontfamily="monospace", pad=2)
            for sp in ax_p.spines.values(): sp.set_color(LINE)
            ax_p.tick_params(colors=DIM, labelsize=7)

        # ── Info panel ───────────────────────────────────────────────
        ax5 = self.ax_inf
        ax5.cla(); ax5.set_facecolor(BG); ax5.axis("off")
        info = [
            ("State",   q_label(sv),                  ACCENT),
            ("Pauli x", f"{bx:.4f}",                  ACC3),
            ("Pauli y", f"{by:.4f}",                  ACC2),
            ("Pauli z", f"{bz:.4f}",                  ACCENT),
            ("P(|0⟩)",  f"{p0:.4f}",                  GREEN),
            ("P(|1⟩)",  f"{p1:.4f}",                  RED),
            ("Phase α",  f"{np.angle(a)*180/np.pi:.1f}°", GREEN),
            ("Phase β",  f"{np.angle(b)*180/np.pi:.1f}°", RED),
        ]
        for i, (k, v, c) in enumerate(info):
            y = 1 - (i + 0.5) / len(info)
            ax5.text(0.02, y, k, color=DIM, fontsize=9,
                     fontfamily="monospace", transform=ax5.transAxes, ha="left")
            ax5.text(0.98, y, v, color=c, fontsize=9,
                     fontfamily="monospace", transform=ax5.transAxes,
                     ha="right", fontweight="bold")
        ax5.set_title("Quantum State Info", color=TEXT, fontsize=9,
                      fontfamily="monospace", pad=3)
        for sp in ax5.spines.values(): sp.set_color(LINE)

        self.cv.draw_idle()
