# Simulador de Campo Eléctrico y Potencial Electrostático (2D / 3D) ⚡

[![CI](https://github.com/thelimmp/electric-field-simulator/actions/workflows/ci.yml/badge.svg)](https://github.com/thelimmp/electric-field-simulator/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt%206-41CD52?style=flat-square&logo=qt&logoColor=white)
![OpenGL](https://img.shields.io/badge/OpenGL-Escena%203D-5586A4?style=flat-square&logo=opengl&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-RK4%20Vectorizado-013243?style=flat-square&logo=numpy&logoColor=white)
![Licencia: MIT](https://img.shields.io/badge/Licencia-MIT-10B981?style=flat-square)

Simulador de escritorio interactivo en **Python (`PySide6`, `PyQtGraph`, `PyOpenGL`, `NumPy`)** que calcula y renderiza en tiempo real el **campo eléctrico (`E`) y el potencial electrostático (`V`)** de configuraciones arbitrarias de cargas puntuales en **modo 2D y 3D OpenGL**, con un motor físico totalmente desacoplado de la interfaz.

## Galería 2D / 3D

| Dipolo 2D (Potencial + Equipotenciales + Flujo) | Dipolo 3D OpenGL con relieve de potencial |
| :---: | :---: |
| <img src="docs/screenshots/01_interface_2d.png" width="440" alt="Dipolo 2D"/> | <img src="docs/screenshots/02_interface_3d.png" width="440" alt="Dipolo 3D OpenGL"/> |
| **Cuadrupolo 2D y líneas de campo** | **Configuración cúbica en 3D** |
| <img src="docs/screenshots/03_quadrupole_2d.png" width="440" alt="Cuadrupolo 2D"/> | <img src="docs/screenshots/04_cube_3d.png" width="440" alt="Cubo 3D"/> |

## Características principales

- **Modo 2D en tiempo real (`PyQtGraph`):** mapa de calor del potencial con escala `arcsinh` (en kV), curvas equipotenciales, líneas de campo con partículas animadas, lectura continua al pasar el cursor y **sonda fija** (`V`, `|E|`).
- **Modo 3D interactivo (`PyOpenGL`):** esferas de carga arrastrables en `XY` (`Shift` + arrastre para altura `Z`), líneas de campo 3D con semillas sobre **esfera de Fibonacci**, integración **RK4 vectorizada** y **relieve de potencial 3D** regulable en `z`.
- **10+ escenas predefinidas:** carga aislada (`+`/`−`), dipolo horizontal/vertical, cargas iguales, triángulo, cuadrupolo, placas paralelas, anillo cargado, tetraedro 3D, cubo 3D y distribución aleatoria.
- **Edición completa e historial:** agrega, arrastra, modifica (`µC`) o elimina cargas con **`Deshacer / Rehacer`** (`Ctrl+Z` / `Ctrl+Y`).
- **Física desacoplada y documentada:** `simulador/fisica.py` y `simulador/lineas_campo.py` no dependen de la GUI (ver formulación matemática en [`docs/fundamento_fisico.md`](docs/fundamento_fisico.md)).

## Controles interactivos

| Acción | Efecto |
| :--- | :--- |
| Arrastrar una carga (2D) | Moverla y recalcular el campo en vivo |
| Doble clic en espacio vacío | Agregar carga positiva (`+`); `Shift` + doble clic agrega negativa (`−`) |
| Clic / Clic derecho sobre carga | Seleccionar y editar valor (`µC`) / Eliminar carga |
| Activar sonda | Fijar una medición de `V` y `\|E\|` en un punto `(x, y)` |
| `Ctrl+Z` / `Ctrl+Y` | Deshacer / Rehacer cambios en la escena |
| `Vista 2D` / `Vista 3D` | Alternar entre el plano 2D y la escena 3D OpenGL |
| En 3D: arrastrar vacío / rueda | Orbitar cámara / Hacer zoom |
| En 3D: arrastrar esfera / `Shift` + arrastrar | Mover carga en el plano `XY` / Ajustar altura `Z` |

## Arquitectura de rendimiento

- ***Broadcasting* en NumPy:** potencial y campo evaluados sobre toda la malla en una sola operación vectorizada (sin bucles Python por celda).
- **RK4 vectorizado:** integra todas las líneas de campo simultáneamente paso a paso (RK2 durante arrastre y RK4 completo al soltar).
- **Curva única con separadores `NaN`:** dibuja todas las líneas en un solo `PlotCurveItem` para minimizar *draw calls*.
- **Renderizado en 2 niveles:** vista ligera mientras se arrastra y máxima resolución tras `160 ms` de inactividad.

## Inicio rápido

```bash
git clone https://github.com/thelimmp/electric-field-simulator.git
cd electric-field-simulator
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS / Linux:      source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Pruebas y CI

```bash
pytest -v
```

Ejecuta **16 pruebas `pytest`** (física 2D/3D, superposición, RK4, presets, animación y cambio de vista 2D/3D en modo Qt *offscreen*). GitHub Actions (`.github/workflows/ci.yml`) instala librerías Qt/OpenGL *headless* y ejecuta toda la suite en cada push.

## Estructura del proyecto

```text
electric-field-simulator/
├── .github/workflows/ci.yml        # pytest headless Qt/OpenGL en CI
├── main.py                         # Punto de entrada y tema oscuro Fusion
├── simulador/
│   ├── constantes.py / modelos.py  # Constantes físicas y CargaPuntual
│   ├── escena.py / presets.py      # Colección, Undo/Redo y 10+ escenas
│   ├── fisica.py / lineas_campo.py # Potencial/campo 2D-3D y RK4 vectorizado
│   └── interfaz/                   # UI PySide6, PyQtGraph 2D y OpenGL 3D
├── docs/
│   ├── fundamento_fisico.md        # Formulación matemática y numérica
│   └── screenshots/                # 4 capturas 2D / 3D
├── tests/                          # 16 pruebas pytest
├── LICENSE
└── README.md
```

## Autor y Licencia

Desarrollado por **Andersson C.** ([@thelimmp](https://github.com/thelimmp)).  
Distribuido bajo la licencia [MIT](LICENSE).
