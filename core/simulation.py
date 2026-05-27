# core/simulation.py  — Shared thread-safe simulation state

import time, threading
from collections import deque
from core.quantum import KET_0, q_bloch


class SimState:
    """Central state hub — all data flows through here."""

    def __init__(self):
        self.session_log  = deque(maxlen=50)
        self.live_qber    = deque(maxlen=500)
        self.bloch_state  = KET_0.copy()
        self.bloch_hist   = deque(maxlen=20)
        self.qubit_log    = deque(maxlen=200)
        self.total_sent   = 0
        self.total_sifted = 0
        self.total_errors = 0
        self.total_eve    = 0
        self._lock = threading.Lock()
        self._cbs  = {"bloch": [], "analytics": [], "qubit": []}

    # ── event subscription ──────────────────────────────────────────
    def on(self, event: str, callback):
        self._cbs.setdefault(event, []).append(callback)

    def _fire(self, event: str, *args):
        for cb in self._cbs.get(event, []):
            try:
                cb(*args)
            except Exception:
                pass

    # ── state pushers ───────────────────────────────────────────────
    def push_state(self, sv):
        with self._lock:
            self.bloch_state = sv.copy()
            self.bloch_hist.append(q_bloch(sv))
        self._fire("bloch")

    def push_qber(self, qber: float):
        self.live_qber.append((time.time(), qber))

    def push_qubit(self, record: dict):
        with self._lock:
            self.qubit_log.appendleft(record)
            self.total_sent += 1
            if record.get("match"):
                self.total_sifted += 1
                if record.get("error"):
                    self.total_errors += 1
            if record.get("eve_hit"):
                self.total_eve += 1
        self._fire("qubit", record)

    def push_session(self, sess: dict):
        self.session_log.append(sess)
        self._fire("analytics")

    @property
    def global_qber(self) -> float:
        return self.total_errors / max(self.total_sifted, 1)
