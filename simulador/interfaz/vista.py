import pyqtgraph as pg
from pyqtgraph.Qt import QtCore

from ..constantes import RADIO_SELECCION

Qt = QtCore.Qt


class VistaInteractiva(pg.ViewBox):
    carga_movida = QtCore.Signal(int, float, float, bool)
    carga_seleccionada = QtCore.Signal(int)
    carga_agregada = QtCore.Signal(float, float, int)
    carga_eliminada = QtCore.Signal(int)
    sonda_fijada = QtCore.Signal(float, float)

    def __init__(self, buscar):
        super().__init__(enableMenu=False)
        self._buscar = buscar
        self._arrastre = None
        self._modo_sonda = False
        self.setMouseEnabled(False, False)
        self.setAspectLocked(True)

    def establecer_modo_sonda(self, activo):
        self._modo_sonda = bool(activo)

    @property
    def modo_sonda_activo(self):
        return self._modo_sonda

    def _carga_en(self, punto):
        identificador = self._buscar(punto.x(), punto.y(), RADIO_SELECCION)
        return -1 if identificador is None else identificador

    def mouseDragEvent(self, ev, axis=None):
        if ev.button() != Qt.MouseButton.LeftButton:
            ev.ignore()
            return
        if ev.isStart():
            inicio = self.mapSceneToView(ev.buttonDownScenePos())
            identificador = self._carga_en(inicio)
            self._arrastre = identificador if identificador > 0 else None
        if self._arrastre is None:
            ev.ignore()
            return
        ev.accept()
        punto = self.mapSceneToView(ev.scenePos())
        self.carga_movida.emit(self._arrastre, punto.x(), punto.y(), bool(ev.isFinish()))
        if ev.isFinish():
            self._arrastre = None

    def mouseClickEvent(self, ev):
        punto = self.mapSceneToView(ev.scenePos())
        identificador = self._carga_en(punto)
        if ev.button() == Qt.MouseButton.LeftButton:
            if self._modo_sonda and identificador < 0:
                self.sonda_fijada.emit(punto.x(), punto.y())
            elif ev.double() and identificador < 0:
                signo = -1 if bool(ev.modifiers() & Qt.KeyboardModifier.ShiftModifier) else 1
                self.carga_agregada.emit(punto.x(), punto.y(), signo)
            elif not ev.double():
                self.carga_seleccionada.emit(identificador)
            ev.accept()
        elif ev.button() == Qt.MouseButton.RightButton:
            if identificador > 0:
                self.carga_eliminada.emit(identificador)
            ev.accept()
        else:
            ev.ignore()

    def wheelEvent(self, ev, axis=None):
        ev.ignore()
