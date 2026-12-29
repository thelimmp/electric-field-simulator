import numpy as np
import pyqtgraph as pg
import pyqtgraph.opengl as gl
from pyqtgraph.Qt import QtCore, QtGui

from ..constantes import DOMINIO, DOMINIO_Z
from ..fisica import escala_potencial, evaluar_potencial_plano_3d, malla_regular, normalizar_potencial
from ..lineas_campo import empaquetar_pares_gl, trazar_lineas_3d
from .lienzo import MAPA_COLOR_POTENCIAL, NIVELES_EQUIPOTENCIALES

COLOR_POSITIVA_3D = (0.89, 0.28, 0.28, 1.0)
COLOR_NEGATIVA_3D = (0.28, 0.48, 0.92, 1.0)
COLOR_CAMPO_3D = (0.20, 0.88, 0.76, 0.72)
COLOR_EQUIPOTENCIAL_3D = (0.76, 0.82, 0.89, 0.78)
ESCALA_RELIEVE_3D = 2.2
_MUESTRAS_FLUJO_3D = 48
_FRACCIONES_FLUJO_3D = np.array([0.0, 1.0 / 3.0, 2.0 / 3.0], dtype=np.float32)

_MALLA_ESFERA_BASE = None


def _malla_esfera():
    global _MALLA_ESFERA_BASE
    if _MALLA_ESFERA_BASE is None:
        _MALLA_ESFERA_BASE = gl.MeshData.sphere(rows=14, cols=20, radius=1.0)
    return _MALLA_ESFERA_BASE


def _tabla_color_3d(alpha=0.58):
    tabla = MAPA_COLOR_POTENCIAL.getLookupTable(0.0, 1.0, 256).astype(np.float32) / 255.0
    colores = np.empty((256, 4), dtype=np.float32)
    colores[:, :3] = tabla[:, :3]
    colores[:, 3] = np.float32(alpha)
    return colores


def _radio_esfera(valor_uc):
    return 0.24 + 0.06 * float(np.sqrt(abs(valor_uc)))


def _puntos_aro_seleccion():
    angulos = np.linspace(0.0, 2.0 * np.pi, 36, endpoint=False, dtype=np.float32)
    c = np.cos(angulos)
    s = np.sin(angulos)
    cero = np.zeros_like(angulos)

    def _pares(x, y, z):
        pts = np.column_stack((x, y, z))
        sig = np.roll(pts, -1, axis=0)
        out = np.empty((len(pts) * 2, 3), dtype=np.float32)
        out[0::2] = pts
        out[1::2] = sig
        return out

    return np.vstack((_pares(c, s, cero), _pares(c, cero, s), _pares(cero, c, s)))


def _puntos_mira_sonda(radio=0.45):
    return np.array(
        [
            [-radio, 0.0, 0.0],
            [radio, 0.0, 0.0],
            [0.0, -radio, 0.0],
            [0.0, radio, 0.0],
            [0.0, 0.0, -radio],
            [0.0, 0.0, radio],
        ],
        dtype=np.float32,
    )


class Lienzo3D(gl.GLViewWidget):
    carga_movida = QtCore.Signal(int, float, float, float, bool)
    carga_seleccionada = QtCore.Signal(int)
    carga_eliminada = QtCore.Signal(int)
    sonda_3d = QtCore.Signal(object, object, object, object)
    sonda_fijada_3d = QtCore.Signal(float, float, float)

    def __init__(self, escena, parent=None):
        super().__init__(parent=parent)
        self._escena = escena
        self._seleccionado = None
        self._activo = False
        self._modo_sonda = False
        self._plano_z = 0.0
        self._arrastre_id = None
        self._arrastre_vertical = False
        self._arrastre_z_ref = 0.0
        self._arrastre_xy_ref = (0.0, 0.0)
        self._posicion_clic = None

        self.setBackgroundColor(QtGui.QColor("#14161a"))
        self.setMouseTracking(True)
        self.reiniciar_camara()

        x0, x1, y0, y1 = DOMINIO
        self.rejilla = gl.GLGridItem(
            size=QtGui.QVector3D(x1 - x0, y1 - y0, 1.0),
            color=(125, 140, 160, 52),
        )
        self.rejilla.setSpacing(1.0, 1.0, 1.0)
        self.rejilla.translate(0.0, 0.0, DOMINIO_Z[0])
        self.addItem(self.rejilla)

        ejes_pos = np.array(
            [
                [-8.0, 0.0, 0.0],
                [8.0, 0.0, 0.0],
                [0.0, -5.0, 0.0],
                [0.0, 5.0, 0.0],
                [0.0, 0.0, -5.0],
                [0.0, 0.0, 5.0],
            ],
            dtype=np.float32,
        )
        ejes_col = np.array(
            [
                [0.85, 0.35, 0.35, 0.45],
                [0.85, 0.35, 0.35, 0.45],
                [0.35, 0.80, 0.45, 0.45],
                [0.35, 0.80, 0.45, 0.45],
                [0.40, 0.62, 0.95, 0.45],
                [0.40, 0.62, 0.95, 0.45],
            ],
            dtype=np.float32,
        )
        self.ejes = gl.GLLinePlotItem(
            pos=ejes_pos,
            color=ejes_col,
            width=1.0,
            antialias=True,
            mode="lines",
            glOptions="translucent",
        )
        self.addItem(self.ejes)

        self._tabla_color = _tabla_color_3d(alpha=0.58)
        self.superficie_potencial = gl.GLSurfacePlotItem(
            computeNormals=False,
            smooth=False,
            drawEdges=False,
            glOptions="translucent",
        )
        self.superficie_potencial.setVisible(False)
        self.addItem(self.superficie_potencial)

        self.equipotenciales = gl.GLLinePlotItem(
            pos=np.zeros((0, 3), dtype=np.float32),
            color=COLOR_EQUIPOTENCIAL_3D,
            width=1.0,
            antialias=True,
            mode="lines",
            glOptions="translucent",
        )
        self.equipotenciales.setVisible(False)
        self.addItem(self.equipotenciales)

        self.curvas_campo = gl.GLLinePlotItem(
            pos=np.zeros((0, 3), dtype=np.float32),
            color=COLOR_CAMPO_3D,
            width=1.0,
            antialias=True,
            mode="lines",
            glOptions="translucent",
        )
        self.curvas_campo.setVisible(False)
        self.addItem(self.curvas_campo)

        self.particulas_campo = gl.GLScatterPlotItem(
            pos=np.zeros((0, 3), dtype=np.float32),
            color=(0.45, 1.0, 0.92, 0.96),
            size=7.0,
            pxMode=True,
            glOptions="translucent",
        )
        self.particulas_campo.setVisible(False)
        self.addItem(self.particulas_campo)

        self._aro_base = _puntos_aro_seleccion()
        self.aro_seleccion = gl.GLLinePlotItem(
            pos=self._aro_base,
            color=(1.0, 0.90, 0.24, 0.95),
            width=1.0,
            antialias=True,
            mode="lines",
            glOptions="translucent",
        )
        self.aro_seleccion.setVisible(False)
        self.addItem(self.aro_seleccion)

        self._mira_base = _puntos_mira_sonda()
        self.marcador_sonda = gl.GLLinePlotItem(
            pos=self._mira_base,
            color=(1.0, 0.86, 0.35, 0.95),
            width=1.0,
            antialias=True,
            mode="lines",
            glOptions="translucent",
        )
        self.marcador_sonda.setVisible(False)
        self.addItem(self.marcador_sonda)

        self._esferas = []
        self._flujo_puntos = np.zeros((0, _MUESTRAS_FLUJO_3D, 3), dtype=np.float32)
        self._flujo_longitudes = np.zeros(0, dtype=np.float32)
        self._mostrar_flujo = True
        self._tiempo_flujo = 0.0
        self._temporizador_flujo = QtCore.QTimer(self)
        self._temporizador_flujo.setInterval(20)
        self._temporizador_flujo.timeout.connect(self._avanzar_flujo)

    def reiniciar_camara(self):
        self.opts["center"] = QtGui.QVector3D(0.0, 0.0, 0.0)
        self.setCameraPosition(distance=18.5, elevation=26.0, azimuth=42.0)

    def establecer_activo(self, activo):
        self._activo = bool(activo)
        if not self._activo:
            self._temporizador_flujo.stop()
        elif self._mostrar_flujo and self._flujo_longitudes.size > 0:
            if not self._temporizador_flujo.isActive():
                self._temporizador_flujo.start()

    def establecer_modo_sonda(self, activo):
        self._modo_sonda = bool(activo)

    def fijar_sonda(self, x, y, z=0.0):
        if x is None or y is None or z is None:
            self.marcador_sonda.setVisible(False)
            return
        desplazado = self._mira_base + np.array([[x, y, z]], dtype=np.float32)
        self.marcador_sonda.setData(pos=desplazado)
        self.marcador_sonda.setVisible(True)

    def _rayo_desde_pantalla(self, pos):
        w = max(1.0, float(self.width()))
        h = max(1.0, float(self.height()))
        viewport = (0, 0, int(w), int(h))
        proj = self.projectionMatrix(viewport, viewport)
        view = self.viewMatrix()
        inv_mvp, ok = (proj * view).inverted()
        if not ok:
            return None, None

        ndc_x = 2.0 * float(pos.x()) / w - 1.0
        ndc_y = 1.0 - 2.0 * float(pos.y()) / h
        cerca = inv_mvp.map(QtGui.QVector3D(ndc_x, ndc_y, -1.0))
        lejos = inv_mvp.map(QtGui.QVector3D(ndc_x, ndc_y, 1.0))
        origen = np.array([cerca.x(), cerca.y(), cerca.z()], dtype=np.float64)
        direccion = np.array(
            [lejos.x() - cerca.x(), lejos.y() - cerca.y(), lejos.z() - cerca.z()],
            dtype=np.float64,
        )
        norma = float(np.linalg.norm(direccion))
        if norma < 1e-12:
            return None, None
        return origen, direccion / norma

    def _buscar_carga_en_rayo(self, origen, direccion):
        if origen is None:
            return None
        mejor_id = None
        mejor_t = float("inf")
        for carga in self._escena.cargas():
            centro = np.array([carga.x, carga.y, carga.z], dtype=np.float64)
            radio = max(0.38, _radio_esfera(carga.valor_uc) * 1.35)
            oc = origen - centro
            b = float(np.dot(oc, direccion))
            c = float(np.dot(oc, oc) - radio * radio)
            disc = b * b - c
            if disc >= 0.0:
                t = -b - float(np.sqrt(disc))
                if t > 0.0 and t < mejor_t:
                    mejor_t = t
                    mejor_id = carga.identificador
        return mejor_id

    def _interseccion_plano_z(self, origen, direccion, z_plano):
        if origen is None or abs(direccion[2]) < 1e-6:
            return None
        t = (z_plano - origen[2]) / direccion[2]
        if t <= 0.0:
            return None
        punto = origen + t * direccion
        return float(punto[0]), float(punto[1]), float(z_plano)

    def _interseccion_eje_z(self, origen, direccion, x_ref, y_ref):
        if origen is None:
            return None
        # Closest point on vertical line (x_ref, y_ref, z) to camera ray
        v = np.array([0.0, 0.0, 1.0], dtype=np.float64)
        p0 = np.array([x_ref, y_ref, 0.0], dtype=np.float64)
        w0 = p0 - origen
        b = float(np.dot(v, direccion))
        denom = 1.0 - b * b
        if abs(denom) < 1e-6:
            return None
        d = float(np.dot(v, w0))
        e = float(np.dot(direccion, w0))
        z = (b * e - d) / denom
        return float(np.clip(z, DOMINIO_Z[0], DOMINIO_Z[1]))

    def mousePressEvent(self, ev):
        self._posicion_clic = ev.position() if hasattr(ev, "position") else ev.pos()
        if ev.button() == QtCore.Qt.MouseButton.LeftButton:
            origen, direccion = self._rayo_desde_pantalla(self._posicion_clic)
            if self._modo_sonda:
                punto = self._interseccion_plano_z(origen, direccion, self._plano_z)
                if punto is not None:
                    self.sonda_fijada_3d.emit(*punto)
                ev.accept()
                return
            identificador = self._buscar_carga_en_rayo(origen, direccion)
            if identificador is not None:
                carga = self._escena.obtener(identificador)
                self._arrastre_id = identificador
                self._arrastre_vertical = bool(ev.modifiers() & QtCore.Qt.KeyboardModifier.ShiftModifier)
                self._arrastre_z_ref = carga.z
                self._arrastre_xy_ref = (carga.x, carga.y)
                self.carga_seleccionada.emit(identificador)
                ev.accept()
                return
        elif ev.button() == QtCore.Qt.MouseButton.RightButton:
            origen, direccion = self._rayo_desde_pantalla(self._posicion_clic)
            identificador = self._buscar_carga_en_rayo(origen, direccion)
            if identificador is not None:
                self.carga_eliminada.emit(identificador)
                ev.accept()
                return
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        pos = ev.position() if hasattr(ev, "position") else ev.pos()
        if self._arrastre_id is not None:
            origen, direccion = self._rayo_desde_pantalla(pos)
            x0, x1, y0, y1 = DOMINIO
            if self._arrastre_vertical:
                z = self._interseccion_eje_z(origen, direccion, *self._arrastre_xy_ref)
                if z is not None:
                    self.carga_movida.emit(
                        self._arrastre_id,
                        self._arrastre_xy_ref[0],
                        self._arrastre_xy_ref[1],
                        z,
                        False,
                    )
            else:
                punto = self._interseccion_plano_z(origen, direccion, self._arrastre_z_ref)
                if punto is not None:
                    nx = min(max(punto[0], x0), x1)
                    ny = min(max(punto[1], y0), y1)
                    self.carga_movida.emit(self._arrastre_id, nx, ny, self._arrastre_z_ref, False)
            ev.accept()
            return

        if ev.buttons() == QtCore.Qt.MouseButton.NoButton and self._activo:
            origen, direccion = self._rayo_desde_pantalla(pos)
            identificador = self._buscar_carga_en_rayo(origen, direccion)
            if identificador is not None:
                carga = self._escena.obtener(identificador)
                if carga is not None:
                    self.sonda_3d.emit(carga.x, carga.y, carga.z, identificador)
            else:
                punto = self._interseccion_plano_z(origen, direccion, self._plano_z)
                if punto is not None:
                    x0, x1, y0, y1 = DOMINIO
                    if x0 <= punto[0] <= x1 and y0 <= punto[1] <= y1:
                        if self._modo_sonda:
                            self.fijar_sonda(*punto)
                        self.sonda_3d.emit(punto[0], punto[1], punto[2], None)
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev):
        if self._arrastre_id is not None and ev.button() == QtCore.Qt.MouseButton.LeftButton:
            carga = self._escena.obtener(self._arrastre_id)
            arrastre_id = self._arrastre_id
            self._arrastre_id = None
            if carga is not None:
                self.carga_movida.emit(arrastre_id, carga.x, carga.y, carga.z, True)
            ev.accept()
            return
        super().mouseReleaseEvent(ev)

    def actualizar_cargas(self, seleccionado):
        self._seleccionado = seleccionado
        cargas = self._escena.cargas()

        while len(self._esferas) < len(cargas):
            esfera = gl.GLMeshItem(
                meshdata=_malla_esfera(),
                smooth=True,
                shader="shaded",
                glOptions="opaque",
            )
            self.addItem(esfera)
            self._esferas.append(esfera)

        seleccion_encontrada = False
        for i, carga in enumerate(cargas):
            esfera = self._esferas[i]
            radio = _radio_esfera(carga.valor_uc)
            color = COLOR_POSITIVA_3D if carga.valor_uc >= 0.0 else COLOR_NEGATIVA_3D
            esfera.setColor(color)
            esfera.resetTransform()
            esfera.scale(radio, radio, radio)
            esfera.translate(carga.x, carga.y, carga.z)
            esfera.setVisible(True)

            if carga.identificador == seleccionado:
                seleccion_encontrada = True
                aro = self._aro_base * np.float32(radio * 1.45) + np.array(
                    [[carga.x, carga.y, carga.z]], dtype=np.float32
                )
                self.aro_seleccion.setData(pos=aro)
                self.aro_seleccion.setVisible(True)

        for esfera in self._esferas[len(cargas) :]:
            esfera.setVisible(False)
        if not seleccion_encontrada:
            self.aro_seleccion.setVisible(False)

    def _actualizar_equipotenciales_3d(self, datos, dominio, plano_z, relieve_3d):
        x0, x1, y0, y1 = dominio
        nx, ny = datos.shape
        dx = (x1 - x0) / nx
        dy = (y1 - y0) / ny
        bloques = []

        for nivel in NIVELES_EQUIPOTENCIALES:
            lineas = pg.isocurve(datos, float(nivel))
            if not lineas:
                continue
            z_nivel = float(plano_z + (ESCALA_RELIEVE_3D * float(nivel) if relieve_3d else 0.0) + 0.025)
            for linea in lineas:
                if len(linea) < 2:
                    continue
                arr = np.asarray(linea, dtype=np.float32)
                wx = x0 + (arr[:, 0] + 0.5) * dx
                wy = y0 + (arr[:, 1] + 0.5) * dy
                wz = np.full(len(arr), z_nivel, dtype=np.float32)
                pts = np.column_stack((wx, wy, wz))
                n = len(pts) - 1
                pares = np.empty((n * 2, 3), dtype=np.float32)
                pares[0::2] = pts[:-1]
                pares[1::2] = pts[1:]
                bloques.append(pares)

        if bloques:
            self.equipotenciales.setData(pos=np.vstack(bloques))
            self.equipotenciales.setVisible(True)
        else:
            self.equipotenciales.setData(pos=np.zeros((0, 3), dtype=np.float32))
            self.equipotenciales.setVisible(False)

    def _preparar_flujo(self, segmentos, signos):
        if not segmentos:
            self._flujo_puntos = np.zeros((0, _MUESTRAS_FLUJO_3D, 3), dtype=np.float32)
            self._flujo_longitudes = np.zeros(0, dtype=np.float32)
            return

        u_grid = np.linspace(0.0, 1.0, _MUESTRAS_FLUJO_3D, dtype=np.float64)
        muestras = []
        longitudes = []

        for segmento, signo in zip(segmentos, signos):
            if len(segmento) < 2:
                continue
            diffs = np.diff(segmento, axis=0)
            pasos = np.sqrt(np.sum(diffs * diffs, axis=1))
            distancias = np.empty(len(segmento), dtype=np.float64)
            distancias[0] = 0.0
            np.cumsum(pasos, out=distancias[1:])
            longitud = float(distancias[-1])
            if longitud <= 1e-6:
                continue

            if signo < 0:
                seg = segmento[::-1]
                distancias = longitud - distancias[::-1]
            else:
                seg = segmento

            objetivo = u_grid * longitud
            xs = np.interp(objetivo, distancias, seg[:, 0])
            ys = np.interp(objetivo, distancias, seg[:, 1])
            zs = np.interp(objetivo, distancias, seg[:, 2])
            muestras.append(np.column_stack((xs, ys, zs)).astype(np.float32))
            longitudes.append(longitud)

        if muestras:
            self._flujo_puntos = np.stack(muestras, axis=0)
            self._flujo_longitudes = np.asarray(longitudes, dtype=np.float32)
        else:
            self._flujo_puntos = np.zeros((0, _MUESTRAS_FLUJO_3D, 3), dtype=np.float32)
            self._flujo_longitudes = np.zeros(0, dtype=np.float32)

    def _interpolar_flujo(self, u):
        pos_f = np.clip(u, 0.0, 1.0) * (_MUESTRAS_FLUJO_3D - 1)
        i0 = np.minimum(pos_f.astype(np.int32), _MUESTRAS_FLUJO_3D - 2)
        frac = (pos_f - i0)[..., None]
        filas = np.arange(self._flujo_longitudes.size, dtype=np.int32)[:, None]
        p0 = self._flujo_puntos[filas, i0]
        p1 = self._flujo_puntos[filas, i0 + 1]
        return p0 + frac * (p1 - p0)

    def _avanzar_flujo(self):
        self._tiempo_flujo += 0.02
        if not self._mostrar_flujo or self._flujo_longitudes.size == 0:
            return

        velocidad = np.float32(1.4)
        u0 = (
            (self._tiempo_flujo * velocidad) / self._flujo_longitudes[:, None]
            + _FRACCIONES_FLUJO_3D[None, :]
        ) % 1.0
        pts = self._interpolar_flujo(u0).reshape(-1, 3)
        self.particulas_campo.setData(pos=pts)

    def actualizar(self, ajustes, seleccionado, rapido):
        posiciones = self._escena.posiciones_3d()
        valores = self._escena.valores()
        self._plano_z = float(ajustes.plano_z)
        self._mostrar_flujo = ajustes.mostrar_lineas and ajustes.animar_flujo

        necesita_potencial = (ajustes.mostrar_potencial or (ajustes.mostrar_equipotenciales and not rapido)) and len(
            valores
        ) > 0

        if necesita_potencial:
            cols = 56 if rapido else min(110, max(68, ajustes.columnas // 3))
            mx, my = malla_regular(DOMINIO, cols, np.float32)
            potencial = evaluar_potencial_plano_3d(mx, my, self._plano_z, posiciones, valores)
            datos = normalizar_potencial(potencial, escala_potencial(valores))

            if ajustes.mostrar_potencial:
                indices_color = np.clip(((datos + 1.0) * 127.5).astype(np.int32), 0, 255)
                colores = self._tabla_color[indices_color]
                if ajustes.relieve_3d:
                    z_vals = (self._plano_z + ESCALA_RELIEVE_3D * datos).astype(np.float32)
                else:
                    z_vals = np.full(datos.shape, self._plano_z, dtype=np.float32)
                self.superficie_potencial.setData(
                    x=mx[:, 0].copy(),
                    y=my[0, :].copy(),
                    z=z_vals,
                    colors=colores.reshape(-1, 4),
                )
                self.superficie_potencial.setVisible(True)
            else:
                self.superficie_potencial.setVisible(False)

            if ajustes.mostrar_equipotenciales and not rapido:
                self._actualizar_equipotenciales_3d(datos, DOMINIO, self._plano_z, ajustes.relieve_3d)
            else:
                self.equipotenciales.setVisible(False)
        else:
            self.superficie_potencial.setVisible(False)
            self.equipotenciales.setVisible(False)

        if ajustes.mostrar_lineas and len(valores):
            if rapido:
                paso, pasos, orden = 0.22, 110, 2
                base = max(6, int(round(ajustes.lineas_base * 0.65)))
            else:
                paso, pasos, orden = 0.12, 240, 4
                base = max(8, int(round(ajustes.lineas_base * 1.15)))
            segmentos, signos = trazar_lineas_3d(posiciones, valores, base, paso, pasos, orden=orden)
            pares = empaquetar_pares_gl(segmentos)
            self.curvas_campo.setData(pos=pares)
            self.curvas_campo.setVisible(pares.size > 0)
            self._preparar_flujo(segmentos, signos)
        else:
            self.curvas_campo.setData(pos=np.zeros((0, 3), dtype=np.float32))
            self.curvas_campo.setVisible(False)
            self._preparar_flujo([], np.zeros(0))

        self.particulas_campo.setVisible(self._mostrar_flujo and self._flujo_longitudes.size > 0)
        if self._mostrar_flujo and self._flujo_longitudes.size > 0:
            if self._activo and not self._temporizador_flujo.isActive():
                self._temporizador_flujo.start()
            self._avanzar_flujo()
        else:
            self._temporizador_flujo.stop()
            self.particulas_campo.setData(pos=np.zeros((0, 3), dtype=np.float32))

        self.actualizar_cargas(seleccionado)
