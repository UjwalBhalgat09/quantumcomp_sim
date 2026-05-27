# Quantum Computing: Securing the Future Today — v6.0

BB84 QKD Simulator built with Tkinter + Matplotlib + Qiskit.

## Quick Start
```bash
pip install -r requirements.txt
python main.py
```

## Project Structure
```
quantum_project/
├── main.py                  # Entry point — builds window & starts event loop
├── requirements.txt
├── core/
│   ├── quantum.py           # Quantum math: encode, measure, Bloch coords
│   ├── simulation.py        # Thread-safe shared state hub (SimState)
│   ├── worker.py            # Off-thread QiskitWorker for qubit processing
│   └── logger.py            # Structured terminal output
├── ui/
│   ├── channel_tab.py       # Animated BB84 transmission + Alice/Eve/Bob panels
│   ├── bloch_tab.py         # 3D Bloch sphere + phase circles
│   ├── analytics_tab.py     # Session QBER charts & global stats
│   └── qubit_log_tab.py     # Real-time scrollable per-qubit table
└── utils/
    ├── constants.py         # Colour palette, layout constants, BB84 symbols
    └── helpers.py           # str↔bits conversion, XOR
```

## What Changed (v5 → v6)

### Removed
- Educational tab (all 9 theory cards, ~500 lines)
- Qiskit circuit preview box (circ_box widget + _show_circuit logic)
- `edu` event channel in SimState

### Performance
- `_tick` uses `draw_idle()` (deferred render) — no forced redraws
- QBER terminal log throttled: only fires when QBER shifts > 2 %
- Qubit log rows capped at 300 to prevent memory growth
- QiskitWorker uses `task_done()` properly for clean queue accounting

### Architecture
- Separated into `core/`, `ui/`, `utils/` packages
- Zero circular imports; each file has one clear responsibility
- `SimState` no longer holds `edu` callbacks

### UI/UX
- Consistent header bar with project title
- Panel borders use entity colour (Alice=cyan, Eve=red, Bob=green)
- All buttons use `cursor="hand2"` for clear interactivity
- Speed slider label updates inline next to slider
- Security status badge updates colour + text on finalize
