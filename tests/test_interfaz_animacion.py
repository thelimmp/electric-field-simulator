import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest
from pyqtgraph.Qt import QtWidgets

from simulador.escena import Escena
from simulador.interfaz.ajustes import Ajustes
from simulador.interfaz.lienzo import Lienzo


@pytest.fixture(scope="module")
def aplicacion():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_flujo_animado_se_mueve_y_se_limpia(aplicacion):
    assert aplicacion is not None
    escena = Escena()
    escena.cargar([(-2.0, 0.0, 4.0), (2.0, 0.0, -4.0)])
    lienzo = Lienzo(escena)
    lienzo._temporizador_flujo.stop()
    ajustes = Ajustes(
        mostrar_potencial=False,
        mostrar_equipotenciales=False,
        lineas_base=4,
    )

    lienzo.actualizar(ajustes, None, rapido=True)
    x_inicial, y_inicial = lienzo.particulas_campo.getData()
    lienzo._avanzar_flujo()
    x_siguiente, y_siguiente = lienzo.particulas_campo.getData()

    assert len(x_inicial) > 0
    assert not (np.allclose(x_inicial, x_siguiente) and np.allclose(y_inicial, y_siguiente))

    ajustes.animar_flujo = False
    lienzo.actualizar(ajustes, None, rapido=True)
    x_pausado, _ = lienzo.particulas_campo.getData()
    assert len(x_pausado) == 0
    assert not lienzo._temporizador_flujo.isActive()

    ajustes.animar_flujo = True
    escena.limpiar()
    lienzo.actualizar(ajustes, None, rapido=True)
    x_limpio, _ = lienzo.particulas_campo.getData()
    assert len(x_limpio) == 0
    assert not lienzo._temporizador_flujo.isActive()
