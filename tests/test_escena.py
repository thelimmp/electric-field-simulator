from simulador.escena import Escena


def test_agregar_mover_eliminar():
    escena = Escena()
    a = escena.agregar(0, 0, 1.0)
    b = escena.agregar(2, 2, -1.0)
    assert len(escena) == 2
    escena.mover(a.identificador, 1.0, 1.0)
    assert escena.obtener(a.identificador).x == 1.0
    escena.eliminar(b.identificador)
    assert len(escena) == 1


def test_buscar_cercana():
    escena = Escena()
    a = escena.agregar(0, 0, 1.0)
    escena.agregar(5, 5, 1.0)
    assert escena.buscar_cercana(0.2, 0.1, 0.5) == a.identificador
    assert escena.buscar_cercana(2.0, 2.0, 0.5) is None


def test_restaurar_instantanea_conserva_ids_y_no_reutiliza_ids():
    escena = Escena()
    primera = escena.agregar(0, 0, 1.0)
    instantanea = escena.instantanea()
    siguiente = escena.agregar(2, 2, -1.0)

    escena.restaurar(instantanea)

    assert escena.cargas()[0].identificador == primera.identificador
    assert len(escena) == 1
    assert escena.agregar(3, 3, 2.0).identificador > siguiente.identificador
