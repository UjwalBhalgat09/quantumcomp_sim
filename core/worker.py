# core/worker.py  — Off-thread Qiskit/NumPy qubit processor

import threading, queue
import numpy as np
from core.quantum import q_measure, q_encode


class QiskitWorker(threading.Thread):
    """Processes qubit jobs off the UI thread. Non-blocking."""

    def __init__(self, job_q: queue.Queue, res_q: queue.Queue):
        super().__init__(daemon=True)
        self._jq = job_q
        self._rq = res_q

    def run(self):
        while True:
            item = self._jq.get()
            if item is None:
                break
            q, eve_p = item
            try:
                st = q["astate"].copy()
                eve_hit = False
                if np.random.random() < eve_p:
                    eb = np.random.choice(["Z", "X"])
                    ev, _ = q_measure(st, basis=eb)
                    st = q_encode(ev, eb)
                    eve_hit = True
                br, _ = q_measure(st, basis=q["bob_basis"])
                err = bool(q["match"] and br != q["alice_bit"])
                self._rq.put({"q": q, "st": st,
                              "eve_hit": eve_hit, "bob_r": br, "error": err})
            except Exception as exc:
                self._rq.put({"q": q, "error": str(exc)})
            finally:
                self._jq.task_done()
