# utils/constants.py  — Colour palette & layout constants

BG    = "#050c14"
BG2   = "#0a1520"
BG3   = "#101d2a"
BG4   = "#182535"
BG5   = "#1e2e3e"
LINE  = "#1c3048"
ACCENT= "#00e5ff"
ACC2  = "#bf5fff"
ACC3  = "#ff9f1c"
TEXT  = "#ddeeff"
DIM   = "#5a7a90"
GREEN = "#00ff88"
RED   = "#ff3355"
GOLD  = "#ffd060"
ALICE = "#00cfff"
EVE   = "#ff2255"
BOB   = "#00ff88"
WHITE = "#ffffff"

SEC = {"SECURE": GREEN, "SUSPICIOUS": GOLD, "ATTACK": RED}

# Channel layout
AX_LO, AX_HI = -0.5, 11.5
CH_Y    = 1.5
ALICE_X = 0.9
BOB_X   = 10.1
EVE_X   = 5.5

STATE_COL = {"|0⟩": GREEN, "|1⟩": RED, "|+⟩": ACCENT, "|−⟩": ACC3}

BB84_SYM = {
    (0, "Z"): "|0⟩", (1, "Z"): "|1⟩",
    (0, "X"): "|+⟩", (1, "X"): "|−⟩",
}
