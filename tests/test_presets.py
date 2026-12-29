from simulador.presets import DESCRIPCIONES_PRESETS, PRESETS


def test_modelos_nuevos_tienen_cargas_esperadas():
    assert set(PRESETS) == set(DESCRIPCIONES_PRESETS)
    assert PRESETS["Carga positiva aislada"]() == [(0.0, 0.0, 5.0)]
    assert PRESETS["Carga negativa aislada"]() == [(0.0, 0.0, -5.0)]

    dipolo = PRESETS["Dipolo vertical"]()
    assert dipolo == [(0.0, 2.0, 5.0), (0.0, -2.0, -5.0)]

    triangulo = PRESETS["Triángulo de cargas"]()
    assert len(triangulo) == 3
    assert sum(carga[2] > 0 for carga in triangulo) == 2
    assert sum(carga[2] < 0 for carga in triangulo) == 1
