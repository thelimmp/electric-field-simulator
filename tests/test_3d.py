import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest
from pyqtgraph.Qt import QtWidgets

from simulador.constantes import K_COULOMB, MICROCULOMB
from simulador.escena import Escena
from simulador.fisica import evaluar_3d, evaluar_potencial, evaluar_potencial_plano_3d, malla_regular
from simulador.interfaz.ajustes import Ajustes
from simulador.interfaz.lienzo3d import Lienzo3D
from simulador.interfaz.ventana import VentanaPrincipal
from simulador.lineas_campo import empaquetar_pares_gl, trazar_lineas_3d


@pytest.fixture(scope="module")
def aplicacion():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_evaluar_3d_carga_en_eje_z():
    posiciones = np.array([[0.0, 0.0, 0.0]])
    valores = np.array([3.0])
    v, ex, ey, ez = evaluar_3d(
        np.array([0.0]),
        np.array([0.0]),
        np.array([2.0]),
        posiciones,
        valores,
        suavizado=0.0,
    )
    q = 3.0 * MICROCULOMB
    assert np.isclose(v[0], K_COULOMB * q / 2.0)
    assert np.isclose(ex[0], 0.0)
    assert np.isclose(ey[0], 0.0)
    assert np.isclose(ez[0], K_COULOMB * q / 4.0)


def test_evaluar_potencial_rapido_coincide_con_3d():
    mx, my = malla_regular((-4.0, 4.0, -3.0, 3.0), 20, np.float32)
    pos2 = np.array([[-1.5, 0.5], [1.5, -0.5]])
    pos3 = np.array([[-1.5, 0.5, 0.0], [1.5, -0.5, 0.0]])
    val = np.array([4.0, -2.5])
    v2 = evaluar_potencial(mx, my, pos2, val)
    v3 = evaluar_potencial_plano_3d(mx, my, 0.0, pos3, val)
    assert np.allclose(v2, v3, rtol=1e-5, atol=1e-3)


def test_trazar_lineas_3d_dipolo_y_empaquetado():
    posiciones = np.array([[-2.0, 0.0, 1.0], [2.0, 0.0, -1.0]])
    valores = np.array([5.0, -5.0])
    segmentos, signos = trazar_lineas_3d(posiciones, valores, lineas_base=10, paso=0.15, max_pasos=180)
    assert len(segmentos) >= 16
    assert len(signos) == len(segmentos)
    pares = empaquetar_pares_gl(segmentos)
    assert pares.ndim == 2 and pares.shape[1] == 3 and len(pares) > 0 and len(pares) % 2 == 0


def test_escena_preserva_z_en_instantanea():
    escena = Escena()
    c = escena.agregar(1.0, 2.0, 5.0, z=-1.5)
    inst = escena.instantanea()
    escena.mover(c.identificador, 3.0, 4.0, z=2.5)
    assert escena.obtener(c.identificador).z == 2.5
    escena.restaurar(inst)
    assert escena.obtener(c.identificador).z == -1.5
    assert escena.posiciones_3d().shape == (1, 3)


def test_lienzo_3d_y_cambio_modo_ventana(aplicacion):
    assert aplicacion is not None
    ventana = VentanaPrincipal()
    ventana.lienzo._temporizador_flujo.stop()
    ventana.lienzo_3d._temporizador_flujo.stop()

    assert not ventana.modo_3d
    ventana.panel.establecer_modo_3d(True)
    assert ventana.modo_3d
    assert ventana.pila_vistas.currentWidget() is ventana.lienzo_3d

    ventana.cargar_preset("Tetraedro (3D)")
    assert len(ventana.escena) == 4
    assert np.any(ventana.escena.posiciones_3d()[:, 2] != 0.0)

    ventana.lienzo_3d._temporizador_flujo.stop()
    ventana.lienzo_3d.actualizar(Ajustes(lineas_base=8), None, rapido=False)
    assert ventana.lienzo_3d._flujo_longitudes.size > 0
    ventana.lienzo_3d._avanzar_flujo()

    ventana.panel.establecer_modo_3d(False)
    assert not ventana.modo_3d
    assert ventana.pila_vistas.currentWidget() is ventana.lienzo
    ventana.close()
