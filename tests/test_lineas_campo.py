import numpy as np

from simulador.lineas_campo import trazar_lineas


def test_lineas_de_dipolo_terminan_en_carga_negativa():
    posiciones = np.array([[-2.0, 0.0], [2.0, 0.0]])
    valores = np.array([5.0, -5.0])
    trazo = trazar_lineas(posiciones, valores, lineas_base=8)
    bloques = np.split(trazo, np.flatnonzero(np.isnan(trazo[:, 0])))
    terminan = 0
    for bloque in bloques:
        bloque = bloque[~np.isnan(bloque[:, 0])]
        if len(bloque) > 1 and np.hypot(*(bloque[-1] - posiciones[1])) < 0.2:
            terminan += 1
    assert terminan >= 4


def test_sin_cargas():
    assert trazar_lineas(np.zeros((0, 2)), np.zeros(0)).shape == (0, 2)
