import numpy as np

from simulador.constantes import K_COULOMB, MICROCULOMB
from simulador.fisica import evaluar


def test_potencial_y_campo_carga_unica():
    posiciones = np.array([[0.0, 0.0]])
    valores = np.array([2.0])
    potencial, ex, ey = evaluar(np.array([2.0]), np.array([0.0]), posiciones, valores, suavizado=0.0)
    q = 2.0 * MICROCULOMB
    assert np.isclose(potencial[0], K_COULOMB * q / 2.0)
    assert np.isclose(ex[0], K_COULOMB * q / 4.0)
    assert np.isclose(ey[0], 0.0)


def test_dipolo_potencial_nulo_en_bisectriz():
    posiciones = np.array([[-1.0, 0.0], [1.0, 0.0]])
    valores = np.array([3.0, -3.0])
    y = np.linspace(-4.0, 4.0, 9)
    potencial, _, _ = evaluar(np.zeros_like(y), y, posiciones, valores)
    assert np.allclose(potencial, 0.0, atol=1e-6)


def test_superposicion():
    a = np.array([[0.0, 0.0]])
    b = np.array([[3.0, 1.0]])
    ambas = np.vstack((a, b))
    punto = (np.array([1.0]), np.array([2.0]))
    va, ea, fa = evaluar(*punto, a, np.array([1.0]))
    vb, eb, fb = evaluar(*punto, b, np.array([-2.0]))
    vt, et, ft = evaluar(*punto, ambas, np.array([1.0, -2.0]))
    assert np.isclose(vt[0], va[0] + vb[0])
    assert np.isclose(et[0], ea[0] + eb[0])
    assert np.isclose(ft[0], fa[0] + fb[0])


def test_escena_vacia():
    v, ex, ey = evaluar(np.zeros((4, 3)), np.zeros((4, 3)), np.zeros((0, 2)), np.zeros(0))
    assert v.shape == (4, 3) and not v.any() and not ex.any() and not ey.any()
