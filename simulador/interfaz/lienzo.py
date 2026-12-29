import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore

from ..constantes import DOMINIO, RADIO_SELECCION
from ..fisica import escala_potencial, evaluar_potencial, malla_regular, normalizar_potencial
from ..lineas_campo import empaquetar_segmentos_2d, trazar_lineas_segmentos
from .vista import VistaInteractiva

COLOR_POSITIVA = (225, 70, 70)
COLOR_NEGATIVA = (70, 120, 235)
COLOR_CAMPO = (50, 225, 195)
NIVELES_EQUIPOTENCIALES = np.linspace(-0.85, 0.85, 13)
MAPA_COLOR_POTENCIAL = pg.ColorMap(
    pos=[0.0, 0.5, 1.0],
    color=[(45, 83, 142), (36, 40, 47), (158, 60, 67)],
)
_MUESTRAS_FLUJO = 64
_FRACCIONES_FLUJO = np.array([0.0, 1.0 / 3.0, 2.0 / 3.0], dtype=np.float32)


def _mapa_color(alpha=255):
    tabla = MAPA_COLOR_POTENCIAL.getLookupTable(0.0, 1.0, 256)
    if alpha == 255:
        return tabla
    columna_alpha = np.full((tabla.shape[0], 1), alpha, dtype=tabla.dtype)
    return np.concatenate((tabla[:, :3], columna_alpha), axis=1)


class Lienzo(pg.PlotWidget):
    sonda = QtCore.Signal(object, object, object)

    def __init__(self, escena, parent=None):
        self._escena = escena
        self._carga_sobrevolada = None
        self._seleccionado = None
        self._activo = True
        self.vista = VistaInteractiva(lambda x, y, r: self._escena.buscar_cercana(x, y, r))
        super().__init__(parent=parent, viewBox=self.vista, background="#14161a")
        x0, x1, y0, y1 = DOMINIO
        self._rect = QtCore.QRectF(x0, y0, x1 - x0, y1 - y0)
        self.setLabel("bottom", "x (m)")
        self.setLabel("left", "y (m)")
        self.showGrid(x=True, y=True, alpha=0.12)
        self.hideButtons()
        self.vista.disableAutoRange()
        self.vista.setRange(xRange=(x0, x1), yRange=(y0, y1), padding=0)

        self.imagen = pg.ImageItem(axisOrder="col-major")
        self._tabla_potencial = _mapa_color()
        self._tabla_transparente = _mapa_color(alpha=0)
        self._tabla_actual_visible = True
        self.imagen.setLookupTable(self._tabla_potencial)
        self.imagen.setZValue(-10)
        self.addItem(self.imagen)

        self.barra_potencial = pg.ColorBarItem(
            values=(-1.0, 1.0),
            width=14,
            colorMap=MAPA_COLOR_POTENCIAL,
            interactive=False,
        )
        self.barra_potencial.setImageItem(self.imagen, insert_in=self.getPlotItem())
        self.getPlotItem().layout.setContentsMargins(1, 24, 1, 1)
        self.barra_potencial.axis.setLabel("Potencial (kV)")
        self.barra_potencial.setToolTip(
            "El color de fondo indica el potencial eléctrico en cada punto. "
            "Azul: negativo; oscuro: cerca de cero; rojo: positivo. "
            "Las etiquetas de esta barra muestran valores en kV."
        )
        self.barra_potencial.setVisible(False)

        self.isocurvas = []
        for nivel in NIVELES_EQUIPOTENCIALES:
            curva = pg.IsocurveItem(level=float(nivel), pen=pg.mkPen((180, 193, 208, 190), width=1))
            curva.setParentItem(self.imagen)
            curva.setPos(0.5, 0.5)
            curva.setZValue(1)
            self.isocurvas.append(curva)

        self.curvas_campo = pg.PlotCurveItem(pen=pg.mkPen((50, 225, 195, 220), width=1.5), connect="finite")
        self.curvas_campo.setZValue(5)
        self.addItem(self.curvas_campo)

        self.flechas_curva = pg.PlotCurveItem(pen=pg.mkPen(COLOR_CAMPO, width=2.0), connect="pairs")
        self.flechas_curva.setZValue(7)
        self.addItem(self.flechas_curva)

        self.particulas_campo = pg.ScatterPlotItem(
            pxMode=True,
            size=7,
            pen=pg.mkPen((225, 255, 248, 220), width=1),
            brush=pg.mkBrush((91, 255, 224, 245)),
        )
        self.particulas_campo.setZValue(8)
        self.particulas_campo.setAcceptedMouseButtons(QtCore.Qt.MouseButton.NoButton)
        self.addItem(self.particulas_campo)

        self._flujo_puntos = np.zeros((0, _MUESTRAS_FLUJO, 2), dtype=np.float32)
        self._flujo_longitudes = np.zeros(0, dtype=np.float32)
        self._mostrar_flujo = True
        self._tiempo_flujo = 0.0
        self._temporizador_flujo = QtCore.QTimer(self)
        self._temporizador_flujo.setInterval(20)
        self._temporizador_flujo.timeout.connect(self._avanzar_flujo)

        self.puntos = pg.ScatterPlotItem(pxMode=True)
        self.puntos.setZValue(10)
        self.puntos.sigClicked.connect(self._al_clic_carga)
        self.addItem(self.puntos)

        self.marcador_sonda = pg.ScatterPlotItem(pxMode=True)
        self.marcador_sonda.setZValue(15)
        self.marcador_sonda.setAcceptedMouseButtons(QtCore.Qt.MouseButton.NoButton)
        self.marcador_sonda.sigClicked.connect(self._al_clic_marcador_sonda)
        self.addItem(self.marcador_sonda)

        self.scene().sigMouseMoved.connect(self._al_mover_cursor)

    def establecer_activo(self, activo):
        self._activo = bool(activo)
        if not self._activo:
            self._temporizador_flujo.stop()
        elif self._mostrar_flujo and self._flujo_longitudes.size > 0:
            if not self._temporizador_flujo.isActive():
                self._temporizador_flujo.start()

    def _al_mover_cursor(self, posicion_escena):
        if not self._activo:
            return
        punto = self.vista.mapSceneToView(posicion_escena)
        x0, x1, y0, y1 = DOMINIO
        if x0 <= punto.x() <= x1 and y0 <= punto.y() <= y1:
            if self.vista.modo_sonda_activo:
                self.fijar_sonda(float(punto.x()), float(punto.y()))
            identificador = self._escena.buscar_cercana(punto.x(), punto.y(), RADIO_SELECCION)
            if identificador != self._carga_sobrevolada:
                self._carga_sobrevolada = identificador
                self.actualizar_cargas(self._seleccionado)
            self.sonda.emit(float(punto.x()), float(punto.y()), identificador)
        else:
            if self._carga_sobrevolada is not None:
                self._carga_sobrevolada = None
                self.actualizar_cargas(self._seleccionado)
            if self.vista.modo_sonda_activo:
                self.fijar_sonda(None, None)

    def actualizar_cargas(self, seleccionado):
        self._seleccionado = seleccionado
        registros = []
        for carga in self._escena.cargas():
            positiva = carga.valor_uc >= 0.0
            elegida = carga.identificador == seleccionado
            sobrevolada = carga.identificador == self._carga_sobrevolada
            if elegida:
                borde = (255, 230, 60)
                ancho_borde = 3
            elif sobrevolada:
                borde = (50, 225, 195)
                ancho_borde = 3
            else:
                borde = (255, 255, 255)
                ancho_borde = 1.5
            registros.append(
                {
                    "pos": (carga.x, carga.y),
                    "size": 14.0 + 4.0 * float(np.sqrt(abs(carga.valor_uc))),
                    "brush": pg.mkBrush(COLOR_POSITIVA if positiva else COLOR_NEGATIVA),
                    "pen": pg.mkPen(borde, width=ancho_borde),
                    "symbol": "o",
                    "data": carga.identificador,
                }
            )
        self.puntos.setData(spots=registros)

    def _al_clic_carga(self, _plot, puntos):
        if len(puntos):
            if self.vista.modo_sonda_activo:
                posicion = puntos[0].pos()
                self.vista.sonda_fijada.emit(posicion.x(), posicion.y())
                return
            identificador = puntos[0].data()
            if identificador is not None:
                self.vista.carga_seleccionada.emit(identificador)

    def _al_clic_marcador_sonda(self, _plot, puntos):
        if self.vista.modo_sonda_activo and len(puntos):
            posicion = puntos[0].pos()
            self.vista.sonda_fijada.emit(posicion.x(), posicion.y())

    def fijar_sonda(self, x, y):
        if x is None or y is None:
            self.marcador_sonda.setData(spots=[])
            return
        self.marcador_sonda.setData(
            spots=[
                {
                    "pos": (x, y),
                    "size": 26,
                    "symbol": "o",
                    "pen": pg.mkPen((255, 215, 90), width=2),
                    "brush": pg.mkBrush(20, 24, 30, 0),
                },
                {
                    "pos": (x, y),
                    "size": 13,
                    "symbol": "x",
                    "pen": pg.mkPen((255, 235, 155), width=2.5),
                },
            ]
        )

    def _actualizar_flechas(self, segmentos, signos, rapido):
        if not segmentos:
            self.flechas_curva.setData([], [])
            self.flechas_curva.setVisible(False)
            return

        max_flechas = 40 if rapido else 80
        salto = max(1, int(np.ceil(len(segmentos) / max_flechas)))
        centros = []
        direcciones = []

        for indice in range(0, len(segmentos), salto):
            segmento = segmentos[indice]
            if len(segmento) < 4:
                continue
            punto = len(segmento) // 2
            direccion = segmento[punto + 1] - segmento[punto - 1]
            if signos[indice] < 0:
                direccion = -direccion
            norma = float(np.hypot(direccion[0], direccion[1]))
            if norma < 1e-12:
                continue
            centros.append(segmento[punto])
            direcciones.append(direccion / norma)

        if not centros:
            self.flechas_curva.setData([], [])
            self.flechas_curva.setVisible(False)
            return

        c = np.asarray(centros, dtype=np.float32)
        d = np.asarray(direcciones, dtype=np.float32)
        perp = np.column_stack((-d[:, 1], d[:, 0]))
        largo = 0.22
        ancho = 0.13
        punta = c + (0.4 * largo) * d
        base = punta - largo * d
        ala_izq = base + ancho * perp
        ala_der = base - ancho * perp

        n = len(c)
        xs = np.empty(n * 4, dtype=np.float32)
        ys = np.empty(n * 4, dtype=np.float32)
        xs[0::4] = ala_izq[:, 0]
        xs[1::4] = punta[:, 0]
        xs[2::4] = ala_der[:, 0]
        xs[3::4] = punta[:, 0]
        ys[0::4] = ala_izq[:, 1]
        ys[1::4] = punta[:, 1]
        ys[2::4] = ala_der[:, 1]
        ys[3::4] = punta[:, 1]

        self.flechas_curva.setData(xs, ys)
        self.flechas_curva.setVisible(True)

    def _preparar_flujo(self, segmentos, signos):
        if not segmentos:
            self._flujo_puntos = np.zeros((0, _MUESTRAS_FLUJO, 2), dtype=np.float32)
            self._flujo_longitudes = np.zeros(0, dtype=np.float32)
            return

        u_grid = np.linspace(0.0, 1.0, _MUESTRAS_FLUJO, dtype=np.float64)
        muestras = []
        longitudes = []

        for segmento, signo in zip(segmentos, signos):
            if len(segmento) < 2:
                continue
            diffs = np.diff(segmento, axis=0)
            pasos = np.hypot(diffs[:, 0], diffs[:, 1])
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
            muestras.append(np.column_stack((xs, ys)).astype(np.float32))
            longitudes.append(longitud)

        if muestras:
            self._flujo_puntos = np.stack(muestras, axis=0)
            self._flujo_longitudes = np.asarray(longitudes, dtype=np.float32)
        else:
            self._flujo_puntos = np.zeros((0, _MUESTRAS_FLUJO, 2), dtype=np.float32)
            self._flujo_longitudes = np.zeros(0, dtype=np.float32)

    def _avanzar_flujo(self):
        self._tiempo_flujo += 0.02
        if not self._mostrar_flujo or self._flujo_longitudes.size == 0:
            return

        velocidad = np.float32(1.2)
        u = ((self._tiempo_flujo * velocidad) / self._flujo_longitudes[:, None] + _FRACCIONES_FLUJO[None, :]) % 1.0
        pos_f = u * (_MUESTRAS_FLUJO - 1)
        i0 = np.minimum(pos_f.astype(np.int32), _MUESTRAS_FLUJO - 2)
        frac = (pos_f - i0)[..., None]

        filas = np.arange(self._flujo_longitudes.size, dtype=np.int32)[:, None]
        p0 = self._flujo_puntos[filas, i0]
        p1 = self._flujo_puntos[filas, i0 + 1]
        pts = p0 + frac * (p1 - p0)
        self.particulas_campo.setData(x=pts[..., 0].ravel(), y=pts[..., 1].ravel())

    def _actualizar_barra_potencial(self, valores, visible):
        escala = escala_potencial(valores)
        self.barra_potencial.setVisible(bool(valores.size) and visible)
        if escala <= 0.0:
            self.barra_potencial.axis.setTicks([])
            return

        posiciones = (-1.0, -0.5, 0.0, 0.5, 1.0)
        marcas = []
        for posicion in posiciones:
            valor_kv = escala * np.sinh(1.8 * posicion) / 1e3
            if abs(valor_kv) >= 100.0:
                texto = f"{valor_kv:.0f}"
            elif abs(valor_kv) >= 10.0:
                texto = f"{valor_kv:.1f}"
            elif abs(valor_kv) >= 1.0:
                texto = f"{valor_kv:.2f}"
            else:
                texto = f"{valor_kv:.2g}"
            marcas.append((posicion, texto))
        self.barra_potencial.axis.setTicks([marcas, []])

    def actualizar(self, ajustes, seleccionado, rapido):
        posiciones = self._escena.posiciones()
        valores = self._escena.valores()
        self._mostrar_flujo = ajustes.mostrar_lineas and ajustes.animar_flujo
        necesita_potencial = ajustes.mostrar_potencial or (ajustes.mostrar_equipotenciales and not rapido)

        if necesita_potencial:
            columnas = max(120, ajustes.columnas // 2) if rapido else ajustes.columnas
            malla_x, malla_y = malla_regular(DOMINIO, columnas, np.float32)
            potencial = evaluar_potencial(malla_x, malla_y, posiciones, valores)
            datos = normalizar_potencial(potencial, escala_potencial(valores))
            self.imagen.setImage(datos, autoLevels=False, levels=(-1.0, 1.0))
            self.imagen.setRect(self._rect)

        mostrar_iso = ajustes.mostrar_equipotenciales and not rapido
        self._actualizar_barra_potencial(
            valores,
            ajustes.mostrar_potencial or ajustes.mostrar_equipotenciales,
        )
        if self._tabla_actual_visible != ajustes.mostrar_potencial:
            self._tabla_actual_visible = ajustes.mostrar_potencial
            self.imagen.setLookupTable(
                self._tabla_potencial if ajustes.mostrar_potencial else self._tabla_transparente
            )
        self.imagen.setVisible(ajustes.mostrar_potencial or mostrar_iso)
        for curva in self.isocurvas:
            if mostrar_iso:
                curva.setData(datos)
            curva.setVisible(mostrar_iso)

        if ajustes.mostrar_lineas and len(valores):
            if rapido:
                paso, pasos, orden = 0.14, 200, 2
            else:
                paso, pasos, orden = 0.06, 520, 4
            base = max(4, ajustes.lineas_base // 2) if rapido else ajustes.lineas_base
            segmentos, signos = trazar_lineas_segmentos(posiciones, valores, base, paso, pasos, orden=orden)
            trazo = empaquetar_segmentos_2d(segmentos)
            self.curvas_campo.setData(trazo[:, 0], trazo[:, 1])
            self.curvas_campo.setVisible(True)
            self._actualizar_flechas(segmentos, signos, rapido)
            self._preparar_flujo(segmentos, signos)
        else:
            self.curvas_campo.setVisible(False)
            self._actualizar_flechas([], np.zeros(0), rapido)
            self._preparar_flujo([], np.zeros(0))

        self.particulas_campo.setVisible(self._mostrar_flujo)
        if self._mostrar_flujo and self._flujo_longitudes.size > 0:
            if self._activo and not self._temporizador_flujo.isActive():
                self._temporizador_flujo.start()
            self._avanzar_flujo()
        else:
            self._temporizador_flujo.stop()
            self.particulas_campo.setData(x=[], y=[])
        self.actualizar_cargas(seleccionado)
