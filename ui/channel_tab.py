# ui/channel_tab.py  — Quantum Channel tab (animated BB84 transmission)

import math, time, queue
import numpy as np
import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from utils.constants import (
    BG, BG2, BG3, BG4, BG5, LINE, ACCENT, ACC2, ACC3,
    TEXT, DIM, GREEN, RED, GOLD, ALICE, EVE, BOB, SEC,
    AX_LO, AX_HI, CH_Y, ALICE_X, BOB_X, EVE_X,
    STATE_COL, BB84_SYM,
)
from utils.helpers import str_to_bits, bits_to_str, xor_bits
from core.quantum import QISKIT_OK, q_encode, KET_0
from core.worker import QiskitWorker
from core.simulation import SimState
import core.logger as clog

_np_encode = q_encode   # alias


class ChannelTab(ttk.Frame):
    GAP      = 1.0
    SPBASE   = 0.5
    EVE_PAUSE= 3

    def __init__(self, nb, sim: SimState):
        super().__init__(nb, style="D.TFrame")
        self.sim = sim
        self._reset_state()
        self._job_q = queue.Queue()
        self._res_q = queue.Queue()
        self._worker = QiskitWorker(self._job_q, self._res_q)
        self._worker.start()
        self._build()
        self._tick()

    # ── internal state ──────────────────────────────────────────────
    def _reset_state(self):
        self._q_prep  = []
        self._flight  = []
        self._done    = []
        self._nxt     = 0
        self._key     = []
        self._n_sift  = 0
        self._n_err   = 0
        self._frame   = 0
        self._running = False
        self._msg_bits= []
        self._message = ""
        self._eve_p   = 0.0
        self._pending = 0
        self._last_qber_log = -1.0   # throttle terminal QBER prints

    # ── build layout ────────────────────────────────────────────────
    def _build(self):
        self.columnconfigure(0, weight=6)
        self.columnconfigure(1, weight=2)
        self.columnconfigure(2, weight=2)
        self.columnconfigure(3, weight=2)
        self.rowconfigure(0, weight=1)

        # left canvas
        left = tk.Frame(self, bg=BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(4, 2), pady=4)
        self.fig = plt.Figure(figsize=(9.5, 7.5), facecolor=BG)
        gs = self.fig.add_gridspec(
            3, 3, height_ratios=[3.8, 1.2, 1.2],
            hspace=0.55, wspace=0.38,
            left=0.02, right=0.99, top=0.97, bottom=0.02,
        )
        self.ax_ch  = self.fig.add_subplot(gs[0, :])
        self.ax_arc = self.fig.add_subplot(gs[1:, 0])
        self.ax_lqb = self.fig.add_subplot(gs[1:, 1])
        self.ax_key = self.fig.add_subplot(gs[1:, 2])
        self.cv = FigureCanvasTkAgg(self.fig, master=left)
        self.cv.get_tk_widget().pack(fill="both", expand=True)

        # side panels
        self._build_alice_panel(
            tk.Frame(self, bg="#050f1a", highlightbackground=ALICE, highlightthickness=2))
        self._build_eve_panel(
            tk.Frame(self, bg="#1a0508", highlightbackground=EVE, highlightthickness=2))
        self._build_bob_panel(
            tk.Frame(self, bg="#051a0f", highlightbackground=BOB, highlightthickness=2))

        self.grid_slaves(row=0, column=1)[0].grid(row=0, column=1, sticky="nsew", padx=(2,1), pady=4)
        self.grid_slaves(row=0, column=2)[0].grid(row=0, column=2, sticky="nsew", padx=1, pady=4)
        self.grid_slaves(row=0, column=3)[0].grid(row=0, column=3, sticky="nsew", padx=(1,4), pady=4)

    # ── helpers ─────────────────────────────────────────────────────
    @staticmethod
    def _section(parent, title, color, bg):
        f = tk.Frame(parent, bg=bg)
        f.pack(fill="x", padx=8, pady=(8, 1))
        tk.Label(f, text=title, bg=bg, fg=color,
                 font=("Consolas", 8, "bold")).pack(anchor="w")
        tk.Frame(f, bg=color, height=1).pack(fill="x", pady=(2, 0))

    @staticmethod
    def _ro_text(parent, height, bg, fg, font_size=9):
        t = tk.Text(parent, height=height, bg=bg, fg=fg,
                    font=("Consolas", font_size, "bold"),
                    relief="flat", bd=6, wrap="word", state="disabled",
                    cursor="arrow")
        t.pack(fill="x", padx=8, pady=(0, 4))
        return t

    @staticmethod
    def _set_ro(widget, txt):
        widget.config(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", txt)
        widget.config(state="disabled")

    # ── Alice panel ─────────────────────────────────────────────────
    def _build_alice_panel(self, p):
        ABG = "#050f1a"
        p.grid(row=0, column=1, sticky="nsew", padx=(2, 1), pady=4)

        tk.Label(p, text="ALICE", bg=ABG, fg=ALICE,
                 font=("Consolas", 13, "bold")).pack(pady=(12, 0))
        tk.Label(p, text="Sender / Key Generator", bg=ABG, fg=DIM,
                 font=("Consolas", 8)).pack(pady=(0, 2))
        eng = "Qiskit Active" if QISKIT_OK else "NumPy Fallback"
        eg  = GREEN if QISKIT_OK else GOLD
        tk.Label(p, text=f" {eng}", bg=ABG, fg=eg,
                 font=("Consolas", 8, "bold")).pack(pady=(0, 4))
        tk.Frame(p, bg=ALICE, height=2).pack(fill="x", padx=6, pady=(0, 4))

        self._section(p, "MESSAGE TO SEND", ALICE, ABG)
        self.msg_txt = tk.Text(p, height=4, bg=BG3, fg=TEXT,
                               insertbackground=ALICE,
                               font=("Consolas", 10), relief="flat", bd=6, wrap="word")
        self.msg_txt.pack(fill="x", padx=8)
        self.msg_txt.insert("1.0", "Hello Bob! Quantum is secure.")

        self._section(p, "TRANSMISSION SPEED", ALICE, ABG)
        spd_row = tk.Frame(p, bg=ABG)
        spd_row.pack(fill="x", padx=8)
        self.spd_v = tk.DoubleVar(value=2.0)
        tk.Scale(spd_row, from_=0.5, to=6.0, resolution=0.5,
                 orient="horizontal", variable=self.spd_v,
                 bg=ABG, fg=TEXT, troughcolor=BG4,
                 activebackground=ALICE, highlightthickness=0,
                 length=120, font=("Consolas", 8)).pack(side="left")
        self.spd_lbl = tk.Label(spd_row, text="2.0x", bg=ABG, fg=ALICE,
                                font=("Consolas", 10, "bold"))
        self.spd_lbl.pack(side="left", padx=4)
        self.spd_v.trace_add("write", lambda *_: self.spd_lbl.config(
            text=f"{self.spd_v.get():.1f}x"))

        self._section(p, "ALICE STATS", ALICE, ABG)
        sf = tk.Frame(p, bg=ABG)
        sf.pack(fill="x", padx=8)

        def astat(lbl, color=TEXT):
            r = tk.Frame(sf, bg=ABG)
            r.pack(fill="x", pady=1)
            tk.Label(r, text=lbl, bg=ABG, fg=DIM,
                     font=("Consolas", 8), width=13, anchor="w").pack(side="left")
            v = tk.Label(r, text="--", bg=ABG, fg=color,
                         font=("Consolas", 9, "bold"))
            v.pack(side="left")
            return v

        self.s_tx   = astat("Qubits sent:", TEXT)
        self.s_sift = astat("Key bits:",   ACCENT)
        self.s_sec  = astat("Security:",   GREEN)

        bf = tk.Frame(p, bg=ABG)
        bf.pack(fill="x", padx=8, pady=(10, 4))
        self.btn_go = tk.Button(
            bf, text="▶  TRANSMIT",
            bg=ALICE, fg="#001a22",
            font=("Consolas", 11, "bold"),
            relief="flat", bd=0, cursor="hand2",
            command=self._start,
        )
        self.btn_go.pack(fill="x", pady=3)
        tk.Button(bf, text="■  STOP / RESET",
                  bg=BG4, fg=RED,
                  font=("Consolas", 10), relief="flat", bd=0,
                  cursor="hand2", command=self._stop).pack(fill="x", pady=3)

        self._section(p, "ENCRYPTED OUTPUT ", ALICE, ABG)
        self.enc_box = self._ro_text(p, 3, BG3, DIM, 8)

    # ── Eve panel ───────────────────────────────────────────────────
    def _build_eve_panel(self, p):
        EBG = "#1a0508"
        p.grid(row=0, column=2, sticky="nsew", padx=1, pady=4)

        tk.Label(p, text="EVE", bg=EBG, fg=EVE,
                 font=("Consolas", 13, "bold")).pack(pady=(12, 0))
        tk.Label(p, text="Eavesdropper / Intercept-Resend",
                 bg=EBG, fg=DIM, font=("Consolas", 8)).pack(pady=(0, 4))
        tk.Frame(p, bg=EVE, height=2).pack(fill="x", padx=6, pady=(0, 4))

        self._section(p, "INTERCEPT PROBABILITY", EVE, EBG)
        ev_row = tk.Frame(p, bg=EBG)
        ev_row.pack(fill="x", padx=8)
        self.eve_v = tk.DoubleVar(value=0.0)
        tk.Scale(ev_row, from_=0, to=1.0, resolution=0.05,
                 orient="horizontal", variable=self.eve_v,
                 bg=EBG, fg=TEXT, troughcolor=BG4,
                 activebackground=EVE, highlightthickness=0,
                 length=120, font=("Consolas", 8)).pack(side="left")
        self.eve_lbl = tk.Label(ev_row, text="0%", bg=EBG, fg=EVE,
                                font=("Consolas", 14, "bold"), width=4)
        self.eve_lbl.pack(side="left", padx=4)
        self.eve_v.trace_add("write", lambda *_: self.eve_lbl.config(
            text=f"{int(self.eve_v.get()*100)}%"))

        self._section(p, "EVE STATS", EVE, EBG)
        ef = tk.Frame(p, bg=EBG)
        ef.pack(fill="x", padx=8)

        def estat(lbl, color=TEXT):
            r = tk.Frame(ef, bg=EBG)
            r.pack(fill="x", pady=1)
            tk.Label(r, text=lbl, bg=EBG, fg=DIM,
                     font=("Consolas", 8), width=13, anchor="w").pack(side="left")
            v = tk.Label(r, text="--", bg=EBG, fg=color,
                         font=("Consolas", 9, "bold"))
            v.pack(side="left")
            return v

        self.s_intc = estat("Intercepted:", EVE)
        self.s_qber = estat("QBER caused:", GOLD)

        self._section(p, "DETECTION STATUS", EVE, EBG)
        self.eve_alert = tk.Label(p, text=" IDLE", bg=EBG, fg=DIM,
                                  font=("Consolas", 12, "bold"), pady=6)
        self.eve_alert.pack(fill="x", padx=8)

        self._section(p, "HOW EVE ATTACKS", EVE, EBG)
        info = (
            "1. Intercepts qubit in flight\n"
            "2. Measures in random basis\n"
            "   (50% chance wrong basis)\n"
            "3. Re-encodes and forwards\n"
            "4. Wrong basis = 25% QBER\n"
            "5. QBER > 15% = detected!\n\n"
            "No-Cloning Theorem ensures\n"
            "Eve CANNOT copy silently."
        )
        tk.Label(p, text=info, bg=EBG, fg=DIM,
                 font=("Consolas", 8), justify="left",
                 anchor="w", padx=8).pack(fill="x", padx=8, pady=(0, 8))

        self._section(p, "EVE CAPTURED BITS (wrong!)", EVE, EBG)
        self.eve_bits_box = self._ro_text(p, 4, BG3, EVE, 8)

    # ── Bob panel ───────────────────────────────────────────────────
    def _build_bob_panel(self, p):
        BBG = "#051a0f"
        p.grid(row=0, column=3, sticky="nsew", padx=(1, 4), pady=4)

        tk.Label(p, text="BOB", bg=BBG, fg=BOB,
                 font=("Consolas", 13, "bold")).pack(pady=(12, 0))
        tk.Label(p, text="Receiver / Key Verifier",
                 bg=BBG, fg=DIM, font=("Consolas", 8)).pack(pady=(0, 4))
        tk.Frame(p, bg=BOB, height=2).pack(fill="x", padx=6, pady=(0, 4))

        self._section(p, "DECRYPTED MESSAGE", BOB, BBG)
        self.bob_box = self._ro_text(p, 5, BG3, BOB, 10)

        self._section(p, "BOB STATS", BOB, BBG)
        bf2 = tk.Frame(p, bg=BBG)
        bf2.pack(fill="x", padx=8)

        def bstat(lbl, color=TEXT):
            r = tk.Frame(bf2, bg=BBG)
            r.pack(fill="x", pady=1)
            tk.Label(r, text=lbl, bg=BBG, fg=DIM,
                     font=("Consolas", 8), width=13, anchor="w").pack(side="left")
            v = tk.Label(r, text="--", bg=BBG, fg=color,
                         font=("Consolas", 9, "bold"))
            v.pack(side="left")
            return v

        self.b_sifted = bstat("Sifted bits:", ACCENT)
        self.b_errors = bstat("Bit errors:",  RED)
        self.b_keylen = bstat("Key length:",  BOB)

        self._section(p, "SECURITY STATUS", BOB, BBG)
        self.sec_banner = tk.Label(p, text=" WAITING", bg=BBG, fg=DIM,
                                   font=("Consolas", 12, "bold"), pady=6)
        self.sec_banner.pack(fill="x", padx=8)

        self._section(p, "ENCRYPTED BYTES RECEIVED", BOB, BBG)
        self.recv_enc_box = self._ro_text(p, 3, BG3, DIM, 8)

        self._section(p, "SIFTED KEY (last 40 bits)", BOB, BBG)
        self.key_box = self._ro_text(p, 3, BG3, ACCENT, 9)

    # ── Transmission logic ──────────────────────────────────────────
    def _start(self):
        if self._running:
            return
        msg = self.msg_txt.get("1.0", "end").strip()
        if not msg:
            return
        self._message = msg
        self._eve_p   = self.eve_v.get()
        self._msg_bits= str_to_bits(msg)
        n = max(len(self._msg_bits) * 2 + 20, 30)

        ab  = np.random.randint(0, 2, n).tolist()
        aba = np.random.choice(["Z", "X"], n).tolist()
        bba = np.random.choice(["Z", "X"], n).tolist()

        self._q_prep = []
        for i in range(n):
            bit, abas, bbas = ab[i], aba[i], bba[i]
            st = q_encode(bit, abas)
            self._q_prep.append({
                "idx": i, "alice_bit": bit, "alice_basis": abas,
                "sym": BB84_SYM[(bit, abas)], "astate": st.copy(),
                "bob_basis": bbas, "match": abas == bbas,
                "key_bit": bit if abas == bbas else None,
                "eve_hit": False, "bob_r": None, "error": False,
            })

        self._flight = []; self._done = []; self._nxt = 0
        self._key = []; self._n_sift = 0; self._n_err = 0
        self._pending = 0; self._last_qber_log = -1.0
        self._running = True
        self.btn_go.config(state="disabled", bg=BG4, fg=DIM)
        self._bob_set("Awaiting secure key...")
        for w in (self.enc_box, self.recv_enc_box, self.eve_bits_box, self.key_box):
            self._set_ro(w, "")
        self.eve_alert.config(text=" MONITORING...", fg=GOLD)
        self.sec_banner.config(text=" TRANSMITTING",  fg=GOLD)
        clog.log("INFO", f"Transmission started — msg={msg!r}  eve={self._eve_p:.0%}")

    def _stop(self):
        self._running = False
        self._flight = []; self._done = []; self._pending = 0
        while not self._res_q.empty():
            try: self._res_q.get_nowait()
            except Exception: pass
        self.btn_go.config(state="normal", bg=ALICE, fg="#001a22")
        self._bob_set("")
        for w in (self.enc_box, self.recv_enc_box, self.eve_bits_box, self.key_box):
            self._set_ro(w, "")
        self.eve_alert.config(text=" IDLE",    fg=DIM)
        self.sec_banner.config(text=" WAITING", fg=DIM)
        clog.log("INFO", "Transmission stopped / reset.")

    def _poll_results(self):
        """Drain result queue — called every tick."""
        while not self._res_q.empty():
            try:
                res = self._res_q.get_nowait()
            except queue.Empty:
                break
            self._pending -= 1
            if "q" not in res:
                continue
            q       = res["q"]
            eve_hit = res.get("eve_hit", False)
            br      = res.get("bob_r", 0)
            err     = res.get("error", False)
            if isinstance(err, str):   # exception string, skip
                continue

            q.update(eve_hit=eve_hit, bob_r=br, error=err)
            self._done.append(q)

            self.sim.push_state(res.get("st", q["astate"]))
            rec = {
                "idx": q["idx"], "alice_bit": q["alice_bit"],
                "alice_basis": q["alice_basis"], "bob_basis": q["bob_basis"],
                "match": q["match"], "eve_hit": eve_hit, "error": err,
                "bob_r": br, "sym": q["sym"],
            }
            self.sim.push_qubit(rec)
            clog.log_qubit(rec)

            if q["match"] and not err:
                self._key.append(q["alice_bit"])
            if q["match"]:
                self._n_sift += 1
                if err: self._n_err += 1

            if self._n_sift > 0:
                qber = self._n_err / self._n_sift
                self.sim.push_qber(qber)
                # terminal QBER log throttle: only when it changes by >2 %
                if abs(qber - self._last_qber_log) > 0.02:
                    clog.log_qber(qber)
                    self._last_qber_log = qber

            if len(self._key) >= len(self._msg_bits):
                self._running = False
                self.after(0, self._finalize)

    def _finalize(self):
        self.btn_go.config(state="normal", bg=ACCENT, fg="#001a22")
        qber = self._n_err / max(self._n_sift, 1)
        sec  = "SECURE" if qber < 0.05 else "SUSPICIOUS" if qber < 0.15 else "ATTACK"

        sess = {
            "msg": self._message, "qber": qber, "security": sec,
            "n_sent": len(self._done), "n_sifted": self._n_sift,
            "n_err": self._n_err,
            "n_eve": sum(1 for q in self._done if q.get("eve_hit")),
            "key_len": len(self._key), "t": __import__("time").time(),
        }
        self.sim.push_session(sess)
        clog.log_session(sess)

        key = self._key[:len(self._msg_bits)]
        if sec == "SECURE":
            dec = bits_to_str(xor_bits(xor_bits(self._msg_bits, key), key))
            self._bob_set(dec)
        elif sec == "SUSPICIOUS":
            self._bob_set("⚠ Channel suspicious — partial decryption.")
        else:
            self._bob_set("🚨 ATTACK DETECTED\nKey discarded — aborting.")

        # show encrypted output
        enc_bytes = xor_bits(self._msg_bits, key)
        enc_str = "".join(str(b) for b in enc_bytes[:64])
        self._set_ro(self.enc_box, enc_str)
        self._set_ro(self.recv_enc_box, enc_str)

        eve_bits = [q.get("bob_r", 0) for q in self._done if q.get("eve_hit")]
        self._set_ro(self.eve_bits_box,
                     " ".join(str(b) for b in eve_bits[:48]) if eve_bits else "(none)")
        self._set_ro(self.key_box,
                     " ".join(str(b) for b in self._key[-40:]))
        self.sec_banner.config(text=f" {sec}", fg=SEC.get(sec, TEXT))
        self.eve_alert.config(
            text=" DETECTED!" if sec == "ATTACK" else " CLEAR" if sec == "SECURE" else " SUSPICIOUS",
            fg=SEC.get(sec, DIM),
        )

    def _bob_set(self, txt):
        self._set_ro(self.bob_box, txt)

    # ── Animation loop ──────────────────────────────────────────────
    def _tick(self):
        if self._running:
            self._update()
        self._draw()
        self._frame += 1
        ms = max(20, int(48 / self.spd_v.get()))
        self.after(ms, self._tick)

    def _update(self):
        speed = self.spd_v.get() * self.SPBASE
        self._poll_results()

        # launch next qubit
        if (self._nxt < len(self._q_prep) and
                (not self._flight or self._flight[-1].get("x", 0) > ALICE_X + self.GAP)):
            q = dict(self._q_prep[self._nxt])
            q["x"]      = float(ALICE_X)
            q["paused"] = 0
            q["past_e"] = False
            self._flight.append(q)
            self._nxt += 1

        keep = []
        for q in self._flight:
            if q["paused"] > 0:
                q["paused"] -= 1
                keep.append(q)
                continue
            q["x"] += speed
            if q["x"] >= EVE_X and not q["past_e"] and self._eve_p > 0:
                q["past_e"] = True
                if np.random.random() < self._eve_p:
                    q["paused"] = self.EVE_PAUSE
            if q["x"] >= BOB_X:
                self._job_q.put((q, self._eve_p))
                self._pending += 1
            else:
                keep.append(q)
        self._flight = keep

    def _draw(self):
        qber     = self._n_err / max(self._n_sift, 1) if self._n_sift else 0
        qber_col = GREEN if qber < 0.05 else GOLD if qber < 0.15 else RED
        n_done   = len(self._done)
        n_eve    = sum(1 for q in self._done if q.get("eve_hit"))

        # ─ Channel ─
        ax = self.ax_ch
        ax.cla()
        ax.set_facecolor(BG)
        ax.set_xlim(AX_LO, AX_HI)
        ax.set_ylim(0, 3)
        ax.axis("off")

        # channel tube (3 glow layers)
        for yc, r, alpha in [(CH_Y, 0.25, 0.10), (CH_Y, 0.18, 0.25), (CH_Y, 0.11, 0.55)]:
            rect = mpatches.FancyBboxPatch(
                (ALICE_X, yc - r), BOB_X - ALICE_X, 2 * r,
                boxstyle="round,pad=0", fc=ACCENT, ec="none", alpha=alpha, zorder=1)
            ax.add_patch(rect)

        # Alice & Bob nodes
        for lbl, x, col in [("ALICE", ALICE_X, ALICE), ("BOB", BOB_X, BOB)]:
            ax.text(x, 0.28, lbl, color=col, ha="center",
                    fontsize=9, fontweight="bold", fontfamily="monospace")
            c = plt.Circle((x, CH_Y), 0.25, color=col, zorder=5)
            ax.add_patch(c)
            ax.text(x, CH_Y, "A" if lbl == "ALICE" else "B",
                    color=BG, ha="center", va="center",
                    fontsize=10, fontweight="bold", zorder=6)

        # Eve node
        ec = RED if self._eve_p > 0 else DIM
        ax.add_patch(plt.Circle((EVE_X, CH_Y), 0.22, color=ec, zorder=5))
        ax.text(EVE_X, CH_Y, "E", color=BG, ha="center", va="center",
                fontsize=9, fontweight="bold", zorder=6)
        ax.text(EVE_X, 0.28, f"EVE {int(self._eve_p*100)}%",
                color=ec, ha="center", fontsize=8,
                fontweight="bold", fontfamily="monospace")

        ax.text((AX_LO + AX_HI) / 2, 2.75,
                "⚛ QUANTUM CHANNEL — BB84 Key Distribution",
                color=TEXT, ha="center", fontsize=11,
                fontweight="bold", fontfamily="monospace")
        ax.text((AX_LO + AX_HI) / 2, 2.45,
                "Qiskit Powered" if QISKIT_OK else "NumPy Fallback",
                color=GREEN if QISKIT_OK else GOLD,
                ha="center", fontsize=8, fontfamily="monospace")

        # flying qubits
        import matplotlib.pyplot as _plt
        for q in self._flight:
            x   = q["x"]
            col = STATE_COL.get(q["sym"], ACCENT)
            for r, a in [(0.20, 0.10), (0.14, 0.22), (0.09, 0.55)]:
                ax.add_patch(_plt.Circle((x, CH_Y), r, color=col, alpha=a, zorder=3))
            ax.add_patch(_plt.Circle((x, CH_Y), 0.06, color=col, zorder=4))
            ax.text(x, CH_Y - 0.40, q["sym"], color=col, ha="center",
                    fontsize=8, fontweight="bold", fontfamily="monospace", zorder=6)

        # recently arrived (faded at Bob)
        for q in self._done[-8:]:
            col = STATE_COL.get(q["sym"], DIM)
            if q.get("error"): col = RED
            ax.add_patch(_plt.Circle((BOB_X + 0.1, CH_Y), 0.04,
                                     color=col, alpha=0.4, zorder=2))

        ax.text(0.5, 2.1,
                f"Sent: {n_done}  |  Key bits: {len(self._key)}"
                f"  |  QBER: {qber:.1%}  |  Intercepted: {n_eve}",
                color=TEXT, ha="left", fontsize=8,
                fontfamily="monospace", transform=ax.transAxes)

        # update side panel labels (cheap — no redraw)
        self.s_tx.config(text=str(n_done))
        self.s_sift.config(text=str(len(self._key)))
        self.s_intc.config(text=str(n_eve))
        self.s_qber.config(text=f"{qber:.1%}", fg=qber_col)
        self.b_sifted.config(text=str(self._n_sift))
        self.b_errors.config(text=str(self._n_err))
        self.b_keylen.config(text=str(len(self._key)))
        if self._n_sift:
            sl = "SECURE" if qber < 0.05 else "SUSPICIOUS" if qber < 0.15 else "ATTACK"
            self.s_sec.config(text=sl, fg=SEC.get(sl, TEXT))

        # ─ QBER arc gauge ─
        import numpy as np
        ax2 = self.ax_arc
        ax2.cla(); ax2.set_facecolor(BG)
        ax2.set_xlim(-1.2, 1.2); ax2.set_ylim(-0.2, 1.2); ax2.axis("off")
        theta0, theta1 = math.pi, 0
        for t0, t1, c in [
            (theta0, theta0 + (theta1 - theta0) * 0.05, GREEN),
            (theta0 + (theta1 - theta0) * 0.05, theta0 + (theta1 - theta0) * 0.15, GOLD),
            (theta0 + (theta1 - theta0) * 0.15, theta1, RED),
        ]:
            ts = np.linspace(t0, t1, 30)
            ax2.plot(np.cos(ts), np.sin(ts), color=c, lw=8, alpha=0.35, solid_capstyle="butt")
        needle = theta0 + (theta1 - theta0) * min(qber / 0.30, 1)
        ax2.annotate("", xy=(0.72 * np.cos(needle), 0.72 * np.sin(needle)),
                     xytext=(0, 0),
                     arrowprops=dict(arrowstyle="->", color=qber_col, lw=2.5))
        ax2.text(0, -0.1, f"{qber:.1%}", color=qber_col,
                 ha="center", fontsize=16, fontweight="bold", fontfamily="monospace")
        ax2.text(0, 0.55, "QBER", color=DIM, ha="center",
                 fontsize=9, fontfamily="monospace")

        # ─ Live QBER history ─
        ax3 = self.ax_lqb
        ax3.cla(); ax3.set_facecolor(BG)
        qber_data = list(self.sim.live_qber)
        if len(qber_data) > 1:
            ts = [v[0] for v in qber_data]
            qs = [v[1] for v in qber_data]
            t0 = ts[0]
            xs = [t - t0 for t in ts]
            ax3.plot(xs, qs, color=ACCENT, lw=1.5, alpha=0.9)
            ax3.fill_between(xs, qs, alpha=0.15, color=ACCENT)
            ax3.axhline(0.05, color=GREEN, lw=1, ls="--", alpha=0.6)
            ax3.axhline(0.15, color=RED,   lw=1, ls="--", alpha=0.6)
        ax3.set_facecolor(BG); ax3.tick_params(colors=DIM, labelsize=7)
        for sp in ax3.spines.values(): sp.set_color(LINE)
        ax3.set_ylabel("QBER", color=DIM, fontsize=8, fontfamily="monospace")
        ax3.set_xlabel("time (s)", color=DIM, fontsize=7, fontfamily="monospace")
        ax3.set_ylim(0, 0.35)
        ax3.set_title("Live QBER", color=TEXT, fontsize=8, fontfamily="monospace", pad=3)

        # ─ Sifted key grid ─
        ax4 = self.ax_key
        ax4.cla(); ax4.set_facecolor(BG); ax4.axis("off")
        ax4.set_title("Sifted Key Bits", color=TEXT, fontsize=8,
                      fontfamily="monospace", pad=3)
        if self._key:
            cols_n = 20
            key_show = self._key[-80:]
            rows = math.ceil(len(key_show) / cols_n)
            for i, b in enumerate(key_show):
                c, r = i % cols_n, i // cols_n
                col  = ACCENT if b == 0 else ACC3
                ax4.text(
                    c / cols_n + 0.025, 1 - (r + 0.5) / max(rows, 1) - 0.02,
                    str(b), color=col, ha="center", va="center",
                    fontsize=7, fontweight="bold", fontfamily="monospace",
                    transform=ax4.transAxes,
                )

        self.cv.draw_idle()
