# core/quantum.py  — Quantum math layer (NumPy + optional Qiskit)

import numpy as np

try:
    from qiskit import QuantumCircuit
    from qiskit_aer import AerSimulator
    _SV_SIM = AerSimulator(method="statevector")
    QISKIT_OK = True
except ImportError:
    QISKIT_OK = False

KET_0 = np.array([1+0j, 0+0j])
KET_1 = np.array([0+0j, 1+0j])
KET_P = np.array([1/np.sqrt(2)+0j,  1/np.sqrt(2)+0j])
KET_M = np.array([1/np.sqrt(2)+0j, -1/np.sqrt(2)+0j])
KET_R = np.array([1/np.sqrt(2)+0j,  0+1j/np.sqrt(2)])
KET_L = np.array([1/np.sqrt(2)+0j,  0-1j/np.sqrt(2)])

NAMED = {
    "|0⟩": KET_0, "|1⟩": KET_1,
    "|+⟩": KET_P, "|−⟩": KET_M,
    "|R⟩": KET_R, "|L⟩": KET_L,
}
NAMED_LIST = list(NAMED.items())

_HX = np.array([[0, 1], [1, 0]], dtype=complex)
_HH = np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)


def q_bloch(sv):
    a, b = sv[0], sv[1]
    return (
        float(2 * np.real(np.conj(a) * b)),
        float(2 * np.imag(np.conj(a) * b)),
        float(abs(a) ** 2 - abs(b) ** 2),
    )


def q_encode(bit: int, basis: str) -> np.ndarray:
    s = KET_0.copy()
    if bit:
        s = _HX @ s
        n = np.linalg.norm(s)
        s /= n if n > 1e-10 else 1
    if basis == "X":
        s = _HH @ s
        n = np.linalg.norm(s)
        s /= n if n > 1e-10 else 1
    return s


def q_measure(sv: np.ndarray, basis: str = "Z"):
    s = sv.copy()
    if basis == "X":
        s = _HH @ s
    p = abs(s[0]) ** 2
    bit = 0 if np.random.random() < p else 1
    result_sv = KET_0.copy() if bit == 0 else KET_1.copy()
    return bit, result_sv


def q_label(sv: np.ndarray) -> str:
    best, best_name = -1.0, "?"
    for name, ket in NAMED_LIST:
        ov = abs(np.vdot(ket, sv)) ** 2
        if ov > best:
            best, best_name = ov, name
    return best_name
