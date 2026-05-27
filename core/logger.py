# core/logger.py  — Structured terminal logger

import time

_LEVEL_COLORS = {
    "INFO":  "\033[36m",
    "KEY":   "\033[32m",
    "WARN":  "\033[33m",
    "ALERT": "\033[31m",
    "RESET": "\033[0m",
}

_qubit_counter = 0   # throttle: print every N qubits
_PRINT_EVERY   = 5


def log(level: str, msg: str):
    ts    = time.strftime("%H:%M:%S")
    color = _LEVEL_COLORS.get(level, "")
    reset = _LEVEL_COLORS["RESET"]
    print(f"{color}[{ts}] [{level:5s}] {msg}{reset}", flush=True)


def log_qubit(record: dict):
    global _qubit_counter
    _qubit_counter += 1
    if _qubit_counter % _PRINT_EVERY != 0:
        return
    eve = "⚡ EVE" if record.get("eve_hit") else "     "
    match = "✓" if record.get("match") else "✗"
    err   = "ERR" if record.get("error") else "   "
    log("INFO", f"Q#{record['idx']:04d} {record['sym']:4s} "
               f"A:{record['alice_basis']} B:{record['bob_basis']} "
               f"match:{match} {err} {eve}")


def log_qber(qber: float):
    if qber < 0.05:
        level, sym = "KEY",   "🟢 SECURE"
    elif qber < 0.15:
        level, sym = "WARN",  "🟡 SUSPICIOUS"
    else:
        level, sym = "ALERT", "🔴 ATTACK DETECTED"
    log(level, f"QBER = {qber:.1%}  →  {sym}")


def log_session(sess: dict):
    log("KEY", "─" * 55)
    log("KEY", f"SESSION COMPLETE  │  msg: {sess['msg'][:30]!r}")
    log("KEY", f"  Sent:{sess['n_sent']}  Sifted:{sess['n_sifted']}  "
               f"Errors:{sess['n_err']}  Eve:{sess['n_eve']}")
    log("KEY", f"  QBER:{sess['qber']:.1%}  Security: {sess['security']}")
    log("KEY", "─" * 55)
