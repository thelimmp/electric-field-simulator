import numpy as np

from .modelos import CargaPuntual


class Escena:
    def __init__(self):
        self._cargas = []
        self._siguiente_id = 1

    def __len__(self):
        return len(self._cargas)

    def cargas(self):
        return list(self._cargas)

    def instantanea(self):
        return tuple(
            (carga.identificador, carga.x, carga.y, carga.valor_uc, carga.z)
            for carga in self._cargas
        )

    def restaurar(self, instantanea):
        self._cargas = [CargaPuntual(*registro) for registro in instantanea]
        if self._cargas:
            siguiente_id = max(carga.identificador for carga in self._cargas) + 1
            self._siguiente_id = max(self._siguiente_id, siguiente_id)

    def agregar(self, x, y, valor_uc, z=0.0):
        carga = CargaPuntual(self._siguiente_id, float(x), float(y), float(valor_uc), float(z))
        self._siguiente_id += 1
        self._cargas.append(carga)
        return carga

    def obtener(self, identificador):
        for carga in self._cargas:
            if carga.identificador == identificador:
                return carga
        return None

    def eliminar(self, identificador):
        self._cargas = [c for c in self._cargas if c.identificador != identificador]

    def limpiar(self):
        self._cargas.clear()

    def mover(self, identificador, x, y, z=None):
        carga = self.obtener(identificador)
        if carga is not None:
            carga.x, carga.y = float(x), float(y)
            if z is not None:
                carga.z = float(z)

    def cambiar_valor(self, identificador, valor_uc):
        carga = self.obtener(identificador)
        if carga is not None:
            carga.valor_uc = float(valor_uc)

    def posiciones(self):
        if not self._cargas:
            return np.zeros((0, 2), dtype=np.float64)
        return np.array([[c.x, c.y] for c in self._cargas], dtype=np.float64)

    def posiciones_3d(self):
        if not self._cargas:
            return np.zeros((0, 3), dtype=np.float64)
        return np.array([[c.x, c.y, c.z] for c in self._cargas], dtype=np.float64)

    def valores(self):
        return np.array([c.valor_uc for c in self._cargas], dtype=np.float64)

    def buscar_cercana(self, x, y, radio):
        mejor, mejor_distancia = None, radio
        for carga in self._cargas:
            distancia = np.hypot(carga.x - x, carga.y - y)
            if distancia <= mejor_distancia:
                mejor, mejor_distancia = carga, distancia
        return None if mejor is None else mejor.identificador

    def cargar(self, definicion):
        self.limpiar()
        for registro in definicion:
            if len(registro) == 4:
                x, y, z, valor = registro
                self.agregar(x, y, valor, z=z)
            else:
                x, y, valor = registro
                self.agregar(x, y, valor, z=0.0)
