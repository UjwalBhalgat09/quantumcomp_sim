# utils/helpers.py  — Bit/string utilities

def str_to_bits(s: str) -> list:
    out = []
    for ch in s.encode("utf-8", errors="replace"):
        for i in range(7, -1, -1):
            out.append((ch >> i) & 1)
    return out

def bits_to_str(bits: list) -> str:
    while len(bits) % 8:
        bits.append(0)
    out = []
    for i in range(0, len(bits), 8):
        b = 0
        for j in range(8):
            b = (b << 1) | bits[i + j]
        out.append(b)
    try:
        return bytes(out).decode("utf-8", errors="replace")
    except Exception:
        return "???"

def xor_bits(a: list, b: list) -> list:
    return [a[i] ^ b[i % len(b)] for i in range(len(a))]
