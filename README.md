# Electric Field & Electrostatic Potential Simulator (2D / 3D) ⚡

[![CI](https://github.com/thelimmp/electric-field-simulator/actions/workflows/ci.yml/badge.svg)](https://github.com/thelimmp/electric-field-simulator/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt%206-41CD52?style=flat-square&logo=qt&logoColor=white)
![OpenGL](https://img.shields.io/badge/OpenGL-3D%20Scene-5586A4?style=flat-square&logo=opengl&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-Vectorized%20RK4-013243?style=flat-square&logo=numpy&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-green?style=flat-square)

Interactive desktop simulator that computes and renders **electric fields (`E`) and electrostatic potential (`V`)** from arbitrary point-charge configurations in **real-time 2D and 3D OpenGL** — built with a fully decoupled, vectorized NumPy physics engine.

**Author:** Andersson C. ([@thelimmp](https://github.com/thelimmp))

---

## Visual Showcase

| 2D Dipole (Potential + Equipotentials + Flow) | 3D OpenGL Dipole with Potential Relief |
| :---: | :---: |
| <img src="docs/screenshots/01_interface_2d.png" width="440" alt="2D Dipole interface"/> | <img src="docs/screenshots/02_interface_3d.png" width="440" alt="3D Dipole OpenGL"/> |
| **2D Quadrupole Field Lines** | **3D Cube Charge Configuration** |
| <img src="docs/screenshots/03_quadrupole_2d.png" width="440" alt="2D Quadrupole"/> | <img src="docs/screenshots/04_cube_3d.png" width="440" alt="3D Cube"/> |

---

## Key Features

- **Real-Time 2D Mode (`PyQtGraph`):** `arcsinh`-scaled potential heatmap (kV), equipotential contours, vectorized field lines with animated flow particles, fixed measurement probe (`V`, `|E|`), live cursor readout, and hover highlight.
- **Interactive 3D OpenGL Mode (`PyOpenGL`):** 3D charge spheres draggable in `XY` (or `Z` with `Shift`), 3D field lines seeded via a **Fibonacci sphere** and integrated with **vectorized RK4**, animated particle flow, and an adjustable `z`-slice **3D potential relief surface**.
- **10+ Built-in Presets:** Single `+`/`−` charge, horizontal & vertical dipoles, equal charges, triangle, quadrupole, parallel plates, charged ring, 3D tetrahedron, 3D cube, and random distribution.
- **Full Editing & Undo/Redo:** Add, drag, edit (`µC`), or remove charges with `Ctrl+Z` / `Ctrl+Y` snapshot history.
- **Decoupled Physics Core:** `simulador/fisica.py` and `simulador/lineas_campo.py` have zero GUI dependencies and are verified by **16 automated `pytest` tests** (see [`docs/fundamento_fisico.md`](docs/fundamento_fisico.md) for the mathematical model).

---

## Interactive Controls

| Action | Effect |
| :--- | :--- |
| Drag a charge (2D) | Move charge and recompute field live |
| Double-click empty space | Add positive (`+`) charge; `Shift` + double-click adds negative (`−`) |
| Click / Right-click charge | Select & edit magnitude (`µC`) / Delete charge |
| Probe toggle | Pin a fixed `(x, y)` probe reading `V` and `\|E\|` |
| `Ctrl+Z` / `Ctrl+Y` | Undo / Redo scene changes |
| `Vista 2D` / `Vista 3D` | Switch between 2D plane and 3D OpenGL scene |
| 3D drag empty / wheel | Orbit camera / Zoom |
| 3D drag sphere / `Shift` + drag | Move charge in `XY` plane / adjust height `Z` |

---

## Performance Architecture

- **NumPy Broadcasting:** Potential and field vectors are computed across the entire grid in single vectorized operations (zero Python per-cell loops).
- **Vectorized RK4 Integration:** All field lines are integrated simultaneously step-by-step (RK2 while dragging, RK4 at full quality on release).
- **Single-Curve Rendering:** All field lines are rendered via one NaN-separated `PlotCurveItem` for minimal draw overhead.
- **Two-Level Rendering:** Lightweight preview mesh during interactive dragging; full-resolution render after release (`160 ms` debounce).

---

## Quick Start

```bash
git clone https://github.com/thelimmp/electric-field-simulator.git
cd electric-field-simulator
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS / Linux:      source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

### Run Tests

```bash
pytest -v
```

---

## Repository Structure

```text
electric-field-simulator/
├── .github/workflows/ci.yml        # Headless Qt/OpenGL pytest CI
├── main.py                         # Application entry point & dark Fusion theme
├── simulador/
│   ├── constantes.py               # Coulomb constant & global simulation params
│   ├── modelos.py                  # Point charge data model
│   ├── escena.py                   # Charge scene & Undo/Redo snapshots
│   ├── presets.py                  # 2D & 3D preset configurations
│   ├── fisica.py                   # Vectorized 2D/3D potential & field (NumPy)
│   ├── lineas_campo.py             # Vectorized RK4 field lines & Fibonacci 3D seeds
│   └── interfaz/                   # PySide6 / PyQtGraph / OpenGL 2D & 3D UI
├── docs/
│   ├── fundamento_fisico.md        # Mathematical & numerical formulation
│   └── screenshots/                # 2D & 3D showcase captures
├── tests/                          # 16 unit & headless UI/animation pytest tests
├── LICENSE
└── requirements.txt
```

---

## Resumen en Español

Simulador de escritorio interactivo en **Python (`PySide6`, `PyQtGraph`, `PyOpenGL`, `NumPy`)** para calcular y visualizar en tiempo real el **campo eléctrico** y el **potencial electrostático** de cargas puntuales en **2D y 3D OpenGL**. Incluye líneas de campo con **RK4 vectorizado** (esfera de Fibonacci en 3D), flujo animado, equipotenciales, relieve de potencial regulable en `z`, sonda de medición, `Deshacer/Rehacer`, **10+ escenas predefinidas**, física desacoplada, **16 tests `pytest`** y CI.

---

## License

Released under the [MIT License](LICENSE) by **Andersson C.** (`@thelimmp`).
