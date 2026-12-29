import numpy as np
from pyqtgraph.Qt import QtCore, QtGui, QtWidgets

from ..constantes import CARGA_INICIAL_UC, DOMINIO, DOMINIO_Z, RADIO_SELECCION
from ..escena import Escena
from ..fisica import evaluar, evaluar_3d
from ..presets import PRESETS
from .lienzo import Lienzo
from .lienzo3d import Lienzo3D
from .panel import PanelControl

RETARDO_CALIDAD_MS = 140
LIMITE_HISTORIAL = 50


class VentanaPrincipal(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Simulador de campo eléctrico y potencial electrostático (2D / 3D)")
        self.resize(1280, 760)

        self.escena = Escena()
        self.seleccionado = None
        self.sonda_fijada = None
        self.modo_3d = False
        self._render_pendiente = False
        self._generador = np.random.default_rng()
        self._historial = []
        self._rehacer_historial = []
        self._arrastre_historial_id = None

        self.lienzo = Lienzo(self.escena)
        self.lienzo_3d = Lienzo3D(self.escena)
        self.pila_vistas = QtWidgets.QStackedWidget()
        self.pila_vistas.addWidget(self.lienzo)
        self.pila_vistas.addWidget(self.lienzo_3d)
        self.setCentralWidget(self.pila_vistas)

        self.panel = PanelControl()
        dock = QtWidgets.QDockWidget("Controles")
        self.panel_scroll = QtWidgets.QScrollArea()
        self.panel_scroll.setWidgetResizable(True)
        self.panel_scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.panel_scroll.setWidget(self.panel)
        dock.setWidget(self.panel_scroll)
        dock.setMinimumWidth(310)
        dock.setFeatures(QtWidgets.QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        self.addDockWidget(QtCore.Qt.DockWidgetArea.RightDockWidgetArea, dock)

        self.etiqueta_sonda = QtWidgets.QLabel("Mueva el cursor sobre el plano")
        self.etiqueta_sonda.setMinimumHeight(28)
        self.etiqueta_sonda.setStyleSheet(
            "color: #e6e9ef; background: #202630; padding: 4px 10px; border-radius: 4px;"
        )
        self.statusBar().setStyleSheet(
            "QStatusBar { background: #1b1f26; border-top: 1px solid #353d49; }"
        )
        self.statusBar().addWidget(self.etiqueta_sonda, 1)

        self._temporizador = QtCore.QTimer(self)
        self._temporizador.setSingleShot(True)
        self._temporizador.setInterval(RETARDO_CALIDAD_MS)
        self._temporizador.timeout.connect(self.renderizar_completo)

        self.lienzo.vista.carga_movida.connect(self._al_mover_2d)
        self.lienzo.vista.carga_seleccionada.connect(self._al_seleccionar)
        self.lienzo.vista.carga_agregada.connect(self._al_agregar_en)
        self.lienzo.vista.carga_eliminada.connect(self._eliminar)
        self.lienzo.sonda.connect(self._al_sondear_2d)
        self.lienzo.vista.sonda_fijada.connect(self._al_fijar_sonda_2d)

        self.lienzo_3d.carga_movida.connect(self._al_mover_3d)
        self.lienzo_3d.carga_seleccionada.connect(self._al_seleccionar)
        self.lienzo_3d.carga_eliminada.connect(self._eliminar)
        self.lienzo_3d.sonda_3d.connect(self._al_sondear_3d)
        self.lienzo_3d.sonda_fijada_3d.connect(self._al_fijar_sonda_3d)

        self.panel.preset_solicitado.connect(self.cargar_preset)
        self.panel.agregar_solicitado.connect(self._al_agregar_aleatoria)
        self.panel.eliminar_solicitado.connect(lambda: self._eliminar(self.seleccionado or -1))
        self.panel.limpiar_solicitado.connect(self._limpiar)
        self.panel.deshacer_solicitado.connect(self.deshacer)
        self.panel.rehacer_solicitado.connect(self.rehacer)
        self.panel.sonda_modo_modificado.connect(self._al_cambiar_modo_sonda)
        self.panel.sonda_limpiar_solicitada.connect(self._limpiar_sonda)
        self.panel.carga_modificada.connect(self._al_cambiar_valor)
        self.panel.posicion_z_modificada.connect(self._al_cambiar_z)
        self.panel.ajustes_modificados.connect(self._al_cambiar_ajustes)
        self.panel.modo_vista_modificado.connect(self.establecer_modo_3d)
        self.panel.camara_reiniciar_solicitada.connect(self.lienzo_3d.reiniciar_camara)

        self._atajo_deshacer = QtGui.QShortcut(QtGui.QKeySequence(QtGui.QKeySequence.StandardKey.Undo), self)
        self._atajo_deshacer.activated.connect(self.deshacer)
        self._atajo_rehacer = QtGui.QShortcut(QtGui.QKeySequence(QtGui.QKeySequence.StandardKey.Redo), self)
        self._atajo_rehacer.activated.connect(self.rehacer)
        self.panel.mostrar_historial(False, False)

        self.cargar_preset("Dipolo", registrar=False)

    def _lienzo_activo(self):
        return self.lienzo_3d if self.modo_3d else self.lienzo

    def establecer_modo_3d(self, activo):
        activo = bool(activo)
        if activo == self.modo_3d:
            return
        self.modo_3d = activo
        self.pila_vistas.setCurrentIndex(1 if activo else 0)
        self.lienzo.establecer_activo(not activo)
        self.lienzo_3d.establecer_activo(activo)
        if self.sonda_fijada is not None:
            x, y, z = self.sonda_fijada
            if activo:
                self.lienzo_3d.fijar_sonda(x, y, z)
            else:
                self.lienzo.fijar_sonda(x, y)
        self.renderizar_completo()

    def _al_cambiar_ajustes(self):
        if self.modo_3d and self.panel.deslizador_plano_z.isSliderDown():
            self.solicitar_render_rapido()
        else:
            self.renderizar_completo()

    def renderizar_completo(self):
        self._temporizador.stop()
        self._lienzo_activo().actualizar(self.panel.ajustes(), self.seleccionado, rapido=False)
        self._refrescar_sonda_fijada()

    def solicitar_render_rapido(self):
        self._temporizador.start()
        if self._render_pendiente:
            return
        self._render_pendiente = True
        QtCore.QTimer.singleShot(0, self._ejecutar_render_rapido)

    def _ejecutar_render_rapido(self):
        self._render_pendiente = False
        self._lienzo_activo().actualizar(self.panel.ajustes(), self.seleccionado, rapido=True)
        self._refrescar_sonda_fijada()

    def _registrar_cambio(self):
        instantanea = self.escena.instantanea()
        if self._historial and self._historial[-1] == instantanea:
            return
        self._historial.append(instantanea)
        if len(self._historial) > LIMITE_HISTORIAL:
            del self._historial[0]
        self._rehacer_historial.clear()
        self._actualizar_botones_historial()

    def _actualizar_botones_historial(self):
        self.panel.mostrar_historial(bool(self._historial), bool(self._rehacer_historial))

    def _restaurar_escena(self, instantanea):
        self.escena.restaurar(instantanea)
        if self.seleccionado is not None and self.escena.obtener(self.seleccionado) is None:
            self._seleccionar(None)
        else:
            self._seleccionar(self.seleccionado)
        self._arrastre_historial_id = None
        self.renderizar_completo()

    def deshacer(self):
        if not self._historial:
            return
        self._rehacer_historial.append(self.escena.instantanea())
        self._restaurar_escena(self._historial.pop())
        self._actualizar_botones_historial()

    def rehacer(self):
        if not self._rehacer_historial:
            return
        self._historial.append(self.escena.instantanea())
        self._restaurar_escena(self._rehacer_historial.pop())
        self._actualizar_botones_historial()

    def _seleccionar(self, identificador):
        self.seleccionado = identificador if identificador and identificador > 0 else None
        carga = None if self.seleccionado is None else self.escena.obtener(self.seleccionado)
        if carga is None:
            self.panel.mostrar_carga(None, None)
        else:
            self.panel.mostrar_carga(carga.valor_uc, carga.z)

    def cargar_preset(self, nombre, registrar=True):
        if registrar:
            self._registrar_cambio()
        self.escena.cargar(PRESETS[nombre]())
        self._seleccionar(None)
        if "(3D)" in nombre and not self.modo_3d:
            self.panel.establecer_modo_3d(True)
        else:
            self.renderizar_completo()

    def _limpiar(self):
        if len(self.escena):
            self._registrar_cambio()
        self.escena.limpiar()
        self._seleccionar(None)
        self.renderizar_completo()

    def _al_mover_2d(self, identificador, x, y, finalizado):
        carga = self.escena.obtener(identificador)
        z = 0.0 if carga is None else carga.z
        self._al_mover_3d(identificador, x, y, z, finalizado)

    def _al_mover_3d(self, identificador, x, y, z, finalizado):
        x0, x1, y0, y1 = DOMINIO
        z0, z1 = DOMINIO_Z
        nx = min(max(x, x0), x1)
        ny = min(max(y, y0), y1)
        nz = min(max(z, z0), z1)
        carga = self.escena.obtener(identificador)
        if carga is not None and (carga.x != nx or carga.y != ny or carga.z != nz):
            if self._arrastre_historial_id != identificador:
                self._registrar_cambio()
                self._arrastre_historial_id = identificador
        self.escena.mover(identificador, nx, ny, nz)
        if identificador != self.seleccionado:
            self._seleccionar(identificador)
        elif carga is not None:
            self.panel.mostrar_carga(carga.valor_uc, carga.z)
        if finalizado:
            self._arrastre_historial_id = None
            self.renderizar_completo()
        else:
            self.solicitar_render_rapido()

    def _al_seleccionar(self, identificador):
        self._seleccionar(identificador)
        self._lienzo_activo().actualizar_cargas(self.seleccionado)

    def _al_agregar_en(self, x, y, signo, z=0.0):
        self._registrar_cambio()
        carga = self.escena.agregar(x, y, signo * CARGA_INICIAL_UC, z=z)
        self._seleccionar(carga.identificador)
        self.renderizar_completo()

    def _al_agregar_aleatoria(self, signo):
        x0, x1, y0, y1 = DOMINIO
        x = float(self._generador.uniform(x0 + 1.5, x1 - 1.5))
        y = float(self._generador.uniform(y0 + 1.0, y1 - 1.0))
        z = float(self._generador.uniform(-2.5, 2.5)) if self.modo_3d else 0.0
        self._al_agregar_en(x, y, signo, z=z)

    def _eliminar(self, identificador):
        if identificador is None or identificador < 0:
            return
        if self.escena.obtener(identificador) is None:
            return
        self._registrar_cambio()
        self.escena.eliminar(identificador)
        if identificador == self.seleccionado:
            self._seleccionar(None)
        self.renderizar_completo()

    def _al_cambiar_valor(self, valor):
        if self.seleccionado is None:
            return
        carga = self.escena.obtener(self.seleccionado)
        if carga is None or carga.valor_uc == valor:
            return
        self._registrar_cambio()
        self.escena.cambiar_valor(self.seleccionado, valor)
        self.solicitar_render_rapido()

    def _al_cambiar_z(self, valor_z):
        if self.seleccionado is None:
            return
        carga = self.escena.obtener(self.seleccionado)
        if carga is None or carga.z == valor_z:
            return
        self._registrar_cambio()
        self.escena.mover(self.seleccionado, carga.x, carga.y, valor_z)
        self.solicitar_render_rapido()

    def _al_sondear_2d(self, x, y, identificador):
        if self.sonda_fijada is not None or x is None or y is None:
            return
        self._actualizar_lectura_2d(x, y, identificador)

    def _al_sondear_3d(self, x, y, z, identificador):
        if self.sonda_fijada is not None or x is None or y is None or z is None:
            return
        self._actualizar_lectura_3d(x, y, z, identificador)

    def _texto_prefijo_sonda(self, identificador):
        carga = None if identificador is None else self.escena.obtener(identificador)
        if self.sonda_fijada is not None:
            texto_sonda = "Sonda fija   |   "
        elif self.lienzo.vista.modo_sonda_activo:
            texto_sonda = "Vista previa de sonda (clic para fijar)   |   "
        else:
            texto_sonda = ""
        texto_carga = ""
        if carga is not None:
            if carga.valor_uc > 0.0:
                tipo = "positiva"
            elif carga.valor_uc < 0.0:
                tipo = "negativa"
            else:
                tipo = "neutra"
            texto_carga = f"Carga {tipo} (q = {carga.valor_uc:+.2f} µC)   |   "
        return texto_sonda + texto_carga

    def _actualizar_lectura_2d(self, x, y, identificador):
        potencial, ex, ey = evaluar(
            np.array([x]), np.array([y]), self.escena.posiciones(), self.escena.valores()
        )
        prefijo = self._texto_prefijo_sonda(identificador)
        self.etiqueta_sonda.setText(
            f"{prefijo}x = {x:6.2f} m   y = {y:6.2f} m   |   "
            f"V = {potencial[0] / 1e3:9.3f} kV   |   |E| = {np.hypot(ex[0], ey[0]) / 1e3:9.3f} kV/m"
        )

    def _actualizar_lectura_3d(self, x, y, z, identificador):
        potencial, ex, ey, ez = evaluar_3d(
            np.array([x]),
            np.array([y]),
            np.array([z]),
            self.escena.posiciones_3d(),
            self.escena.valores(),
        )
        prefijo = self._texto_prefijo_sonda(identificador)
        modulo = float(np.sqrt(ex[0] ** 2 + ey[0] ** 2 + ez[0] ** 2))
        self.etiqueta_sonda.setText(
            f"{prefijo}x = {x:5.2f} m   y = {y:5.2f} m   z = {z:5.2f} m   |   "
            f"V = {potencial[0] / 1e3:9.3f} kV   |   |E| = {modulo / 1e3:9.3f} kV/m"
        )

    def _al_cambiar_modo_sonda(self, activo):
        self.lienzo.vista.establecer_modo_sonda(activo)
        self.lienzo_3d.establecer_modo_sonda(activo)
        self.panel.mostrar_modo_sonda(activo)
        if activo:
            self.etiqueta_sonda.setText("Modo sonda activo: haz clic en el plano para fijar V y E.")
        elif self.sonda_fijada is not None:
            x, y, z = self.sonda_fijada
            self.lienzo.fijar_sonda(x, y)
            self.lienzo_3d.fijar_sonda(x, y, z)
            self._refrescar_sonda_fijada()
        else:
            self.lienzo.fijar_sonda(None, None)
            self.lienzo_3d.fijar_sonda(None, None, None)
            self.etiqueta_sonda.setText("Mueva el cursor sobre el plano")

    def _al_fijar_sonda_2d(self, x, y):
        self._al_fijar_sonda_3d(x, y, 0.0)

    def _al_fijar_sonda_3d(self, x, y, z):
        x0, x1, y0, y1 = DOMINIO
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return
        self.sonda_fijada = (x, y, z)
        self.lienzo.fijar_sonda(x, y)
        self.lienzo_3d.fijar_sonda(x, y, z)
        self.panel.mostrar_sonda_fijada(True)
        if self.panel.boton_sonda.isChecked():
            self.panel.boton_sonda.setChecked(False)
        self._refrescar_sonda_fijada()

    def _limpiar_sonda(self):
        self.sonda_fijada = None
        self.lienzo.fijar_sonda(None, None)
        self.lienzo_3d.fijar_sonda(None, None, None)
        self.panel.mostrar_sonda_fijada(False)
        self.etiqueta_sonda.setText("Sonda retirada. Mueva el cursor sobre el plano.")

    def _refrescar_sonda_fijada(self):
        if self.sonda_fijada is None:
            return
        x, y, z = self.sonda_fijada
        if self.modo_3d:
            self._actualizar_lectura_3d(x, y, z, None)
        else:
            identificador = self.escena.buscar_cercana(x, y, RADIO_SELECCION)
            self._actualizar_lectura_2d(x, y, identificador)
