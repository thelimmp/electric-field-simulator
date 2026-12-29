from pyqtgraph.Qt import QtCore, QtGui, QtWidgets

from ..constantes import CARGA_MAXIMA_UC, DOMINIO, DOMINIO_Z
from ..presets import DESCRIPCIONES_PRESETS, PRESETS
from .ajustes import Ajustes

_AYUDA_2D = (
    "En el plano 2D:\n"
    "• Doble clic en un espacio vacío: agregar carga positiva\n"
    "• Shift + doble clic: agregar carga negativa\n"
    "• Arrastrar: mover carga; clic: seleccionarla\n"
    "• Clic derecho: eliminar carga\n"
    "• Sonda activa: clic en el plano para fijar V y E\n"
    "• Deshacer/Rehacer: Ctrl+Z / Ctrl+Y"
)

_AYUDA_3D = (
    "En la vista 3D:\n"
    "• Arrastrar espacio vacío: rotar cámara; rueda: zoom\n"
    "• Clic en esfera: seleccionar carga\n"
    "• Arrastrar esfera: mover en XY\n"
    "• Shift + arrastrar esfera: mover en altura Z\n"
    "• Clic derecho en esfera: eliminar carga\n"
    "• Sonda activa: clic en el plano de corte para fijar V y E\n"
    "• Deshacer/Rehacer: Ctrl+Z / Ctrl+Y"
)


def _icono_preset(nombre, cargas):
    if nombre == "Aleatorio":
        cargas = [(-5.0, -2.0, 1.0), (0.0, 2.0, -1.0), (5.0, -1.0, 1.0)]

    x0, x1, y0, y1 = DOMINIO
    ancho, alto = 68, 40
    pixmap = QtGui.QPixmap(ancho, alto)
    pixmap.fill(QtGui.QColor("#202630"))
    pintor = QtGui.QPainter(pixmap)
    pintor.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    pintor.setFont(QtGui.QFont("Segoe UI", 7, QtGui.QFont.Weight.Bold))
    for registro in cargas:
        x, y = registro[0], registro[1]
        valor = registro[-1]
        px = 4 + (x - x0) / (x1 - x0) * (ancho - 8)
        py = alto - 4 - (y - y0) / (y1 - y0) * (alto - 8)
        radio = min(5.5, 3.2 + 0.45 * float(abs(valor) ** 0.5))
        color = QtGui.QColor("#e14646" if valor >= 0 else "#4678eb")
        pintor.setPen(QtGui.QPen(QtGui.QColor("#f3f6fb"), 0.8))
        pintor.setBrush(color)
        pintor.drawEllipse(QtCore.QPointF(px, py), radio, radio)
        pintor.setPen(QtGui.QColor("#ffffff"))
        rectangulo = QtCore.QRectF(px - radio, py - radio, radio * 2, radio * 2)
        pintor.drawText(
            rectangulo,
            QtCore.Qt.AlignmentFlag.AlignCenter,
            "+" if valor >= 0 else "−",
        )
    pintor.end()
    return QtGui.QIcon(pixmap)


class PanelControl(QtWidgets.QWidget):
    preset_solicitado = QtCore.Signal(str)
    agregar_solicitado = QtCore.Signal(int)
    eliminar_solicitado = QtCore.Signal()
    limpiar_solicitado = QtCore.Signal()
    deshacer_solicitado = QtCore.Signal()
    rehacer_solicitado = QtCore.Signal()
    sonda_modo_modificado = QtCore.Signal(bool)
    sonda_limpiar_solicitada = QtCore.Signal()
    carga_modificada = QtCore.Signal(float)
    posicion_z_modificada = QtCore.Signal(float)
    ajustes_modificados = QtCore.Signal()
    modo_vista_modificado = QtCore.Signal(bool)
    camara_reiniciar_solicitada = QtCore.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(
            """
            QWidget { color: #e6e9ef; }
            QGroupBox {
                font-weight: 600;
                border: 1px solid #353d49;
                border-radius: 9px;
                margin-top: 12px;
                padding: 14px 10px 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 6px;
                color: #aebbd0;
            }
            QPushButton, QComboBox, QDoubleSpinBox {
                border: 1px solid #394351;
                border-radius: 6px;
                padding: 7px 9px;
                background: #222832;
            }
            QPushButton { text-align: left; }
            QPushButton:hover, QComboBox:hover, QDoubleSpinBox:hover {
                border-color: #69a5ff;
                background: #2a3442;
            }
            QPushButton#botonCargar {
                background: #2867c7;
                border-color: #4388ed;
                font-weight: 600;
            }
            QPushButton#botonCargar:hover { background: #3478df; }
            QPushButton#botonModo {
                text-align: center;
                font-weight: 600;
            }
            QPushButton#botonModo:checked {
                background: #2867c7;
                border-color: #5ea0ff;
                color: #ffffff;
            }
            QPushButton#botonPositiva { color: #ff9a9a; }
            QPushButton#botonNegativa { color: #9bbdff; }
            QPushButton#botonSonda:checked {
                background: #176e64;
                border-color: #32c8ad;
            }
            QComboBox QAbstractItemView {
                background: #222832;
                selection-background-color: #2867c7;
            }
            QCheckBox { spacing: 8px; }
            QSlider::groove:horizontal {
                height: 5px;
                background: #394351;
                border-radius: 2px;
            }
            QSlider::handle:horizontal {
                width: 14px;
                margin: -5px 0;
                border-radius: 7px;
                background: #69a5ff;
            }
            QToolButton {
                color: #9fc2ff;
                font-weight: 600;
                text-align: left;
                padding: 5px;
            }
            QLabel#descripcionPreset {
                color: #aeb8c7;
                background: #202630;
                border-radius: 6px;
                padding: 8px;
            }
            """
        )
        capa = QtWidgets.QVBoxLayout(self)
        capa.setContentsMargins(12, 12, 12, 12)
        capa.setSpacing(10)

        titulo = QtWidgets.QLabel("Laboratorio electrostático")
        titulo.setStyleSheet("font-size: 16px; font-weight: 700; color: #f3f6fb;")
        subtitulo = QtWidgets.QLabel("Configura cargas y explora sus campos en 2D y 3D.")
        subtitulo.setStyleSheet("color: #aeb8c7;")
        capa.addWidget(titulo)
        capa.addWidget(subtitulo)

        grupo_modo = QtWidgets.QGroupBox("Modo de vista")
        fila_modo = QtWidgets.QHBoxLayout(grupo_modo)
        self.boton_modo_2d = QtWidgets.QPushButton("Vista 2D")
        self.boton_modo_2d.setObjectName("botonModo")
        self.boton_modo_2d.setCheckable(True)
        self.boton_modo_2d.setChecked(True)
        self.boton_modo_3d = QtWidgets.QPushButton("Vista 3D")
        self.boton_modo_3d.setObjectName("botonModo")
        self.boton_modo_3d.setCheckable(True)
        self._grupo_botones_modo = QtWidgets.QButtonGroup(self)
        self._grupo_botones_modo.setExclusive(True)
        self._grupo_botones_modo.addButton(self.boton_modo_2d, 0)
        self._grupo_botones_modo.addButton(self.boton_modo_3d, 1)
        self.boton_modo_3d.toggled.connect(self._al_cambiar_modo)
        fila_modo.addWidget(self.boton_modo_2d)
        fila_modo.addWidget(self.boton_modo_3d)
        capa.addWidget(grupo_modo)

        grupo_historial = QtWidgets.QGroupBox("Historial")
        fila_historial = QtWidgets.QHBoxLayout(grupo_historial)
        self.boton_deshacer = QtWidgets.QPushButton("Deshacer")
        self.boton_deshacer.setIcon(self.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_ArrowBack))
        self.boton_deshacer.setToolTip("Deshacer el último cambio (Ctrl+Z).")
        self.boton_deshacer.setEnabled(False)
        self.boton_deshacer.clicked.connect(self.deshacer_solicitado.emit)
        self.boton_rehacer = QtWidgets.QPushButton("Rehacer")
        self.boton_rehacer.setIcon(self.style().standardIcon(QtWidgets.QStyle.StandardPixmap.SP_ArrowForward))
        self.boton_rehacer.setToolTip("Rehacer el cambio deshecho (Ctrl+Y).")
        self.boton_rehacer.setEnabled(False)
        self.boton_rehacer.clicked.connect(self.rehacer_solicitado.emit)
        fila_historial.addWidget(self.boton_deshacer)
        fila_historial.addWidget(self.boton_rehacer)
        capa.addWidget(grupo_historial)

        grupo_escena = QtWidgets.QGroupBox("Escenas predefinidas")
        capa_escena = QtWidgets.QVBoxLayout(grupo_escena)
        self.selector_preset = QtWidgets.QComboBox()
        self.selector_preset.setIconSize(QtCore.QSize(68, 40))
        for nombre, crear in PRESETS.items():
            cargas = crear() if nombre != "Aleatorio" else []
            self.selector_preset.addItem(_icono_preset(nombre, cargas), nombre)
            self.selector_preset.setItemData(
                self.selector_preset.count() - 1,
                DESCRIPCIONES_PRESETS[nombre],
                QtCore.Qt.ItemDataRole.ToolTipRole,
            )
        self.selector_preset.setCurrentText("Dipolo")
        self.descripcion_preset = QtWidgets.QLabel()
        self.descripcion_preset.setObjectName("descripcionPreset")
        self.descripcion_preset.setWordWrap(True)
        self._actualizar_descripcion_preset(self.selector_preset.currentText())
        self.selector_preset.currentTextChanged.connect(self._actualizar_descripcion_preset)
        boton_preset = QtWidgets.QPushButton("Cargar configuración")
        boton_preset.setObjectName("botonCargar")
        boton_preset.clicked.connect(lambda: self.preset_solicitado.emit(self.selector_preset.currentText()))
        boton_positiva = QtWidgets.QPushButton("Agregar carga positiva (+)")
        boton_positiva.setObjectName("botonPositiva")
        boton_positiva.setToolTip("Agrega una carga positiva en una posición aleatoria.")
        boton_positiva.clicked.connect(lambda: self.agregar_solicitado.emit(1))
        boton_negativa = QtWidgets.QPushButton("Agregar carga negativa (−)")
        boton_negativa.setObjectName("botonNegativa")
        boton_negativa.setToolTip("Agrega una carga negativa en una posición aleatoria.")
        boton_negativa.clicked.connect(lambda: self.agregar_solicitado.emit(-1))
        boton_eliminar = QtWidgets.QPushButton("Eliminar carga seleccionada")
        boton_eliminar.clicked.connect(self.eliminar_solicitado.emit)
        boton_limpiar = QtWidgets.QPushButton("Limpiar escena")
        boton_limpiar.clicked.connect(self.limpiar_solicitado.emit)
        for widget in (
            self.selector_preset,
            self.descripcion_preset,
            boton_preset,
            boton_positiva,
            boton_negativa,
            boton_eliminar,
            boton_limpiar,
        ):
            capa_escena.addWidget(widget)
        capa.addWidget(grupo_escena)

        grupo_carga = QtWidgets.QGroupBox("Carga seleccionada")
        formulario = QtWidgets.QFormLayout(grupo_carga)
        self.caja_carga = QtWidgets.QDoubleSpinBox()
        self.caja_carga.setRange(-CARGA_MAXIMA_UC, CARGA_MAXIMA_UC)
        self.caja_carga.setSingleStep(0.5)
        self.caja_carga.setDecimals(2)
        self.caja_carga.setSuffix(" µC")
        self.caja_carga.setToolTip("El signo determina si la carga es positiva o negativa.")
        self.caja_carga.setEnabled(False)
        self.caja_carga.valueChanged.connect(self.carga_modificada.emit)
        formulario.addRow("q:", self.caja_carga)

        self.etiqueta_z = QtWidgets.QLabel("z:")
        self.caja_z = QtWidgets.QDoubleSpinBox()
        self.caja_z.setRange(DOMINIO_Z[0], DOMINIO_Z[1])
        self.caja_z.setSingleStep(0.25)
        self.caja_z.setDecimals(2)
        self.caja_z.setSuffix(" m")
        self.caja_z.setToolTip("Altura z de la carga en el espacio 3D.")
        self.caja_z.setEnabled(False)
        self.caja_z.valueChanged.connect(self.posicion_z_modificada.emit)
        formulario.addRow(self.etiqueta_z, self.caja_z)
        self.etiqueta_z.setVisible(False)
        self.caja_z.setVisible(False)
        capa.addWidget(grupo_carga)

        grupo_vista = QtWidgets.QGroupBox("Visualización")
        capa_vista = QtWidgets.QVBoxLayout(grupo_vista)
        self.marca_potencial = QtWidgets.QCheckBox("Mapa de potencial")
        self.marca_potencial.setToolTip("El azul representa potencial negativo y el rojo, positivo.")
        self.marca_lineas = QtWidgets.QCheckBox("Líneas de campo")
        self.marca_lineas.setToolTip(
            "Las líneas turquesas muestran el campo eléctrico de cargas positivas hacia negativas."
        )
        self.marca_flujo = QtWidgets.QCheckBox("Animar flujo del campo")
        self.marca_flujo.setChecked(True)
        self.marca_flujo.setToolTip(
            "Muestra partículas que recorren las líneas en el sentido del campo eléctrico."
        )
        self.marca_equipotenciales = QtWidgets.QCheckBox("Equipotenciales")
        self.marca_equipotenciales.setToolTip("Cada curva une puntos con el mismo potencial eléctrico.")
        for marca in (
            self.marca_potencial,
            self.marca_lineas,
            self.marca_flujo,
            self.marca_equipotenciales,
        ):
            marca.setChecked(True)
            marca.toggled.connect(lambda _=None: self.ajustes_modificados.emit())
            capa_vista.addWidget(marca)

        leyenda = QtWidgets.QLabel(
            "<b>Cargas:</b> <span style='color:#e14646'>rojas (+)</span>, "
            "<span style='color:#4678eb'>azules (−)</span>.<br>"
            "<b>Potencial:</b> azul (−), oscuro (cerca de 0), rojo (+).<br>"
            "<b>Campo:</b> líneas turquesas; equipotenciales claras.<br>"
            "<b>Sonda fija:</b> mira amarilla."
        )
        leyenda.setWordWrap(True)
        capa_vista.addWidget(leyenda)
        self.boton_sonda = QtWidgets.QPushButton("Colocar sonda en el plano")
        self.boton_sonda.setObjectName("botonSonda")
        self.boton_sonda.setCheckable(True)
        self.boton_sonda.setToolTip(
            "Actívalo y haz clic en el plano. Aparecerá una mira amarilla con los valores de V y E."
        )
        self.boton_sonda.toggled.connect(self.sonda_modo_modificado.emit)
        capa_vista.addWidget(self.boton_sonda)
        self.boton_quitar_sonda = QtWidgets.QPushButton("Quitar sonda")
        self.boton_quitar_sonda.setEnabled(False)
        self.boton_quitar_sonda.clicked.connect(self.sonda_limpiar_solicitada.emit)
        capa_vista.addWidget(self.boton_quitar_sonda)
        capa.addWidget(grupo_vista)

        self.grupo_3d = QtWidgets.QGroupBox("Opciones 3D")
        capa_3d = QtWidgets.QVBoxLayout(self.grupo_3d)
        self.etiqueta_plano_z = QtWidgets.QLabel("Plano de potencial: z = 0.0 m")
        self.deslizador_plano_z = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.deslizador_plano_z.setRange(-50, 50)
        self.deslizador_plano_z.setValue(0)
        self.deslizador_plano_z.valueChanged.connect(self._al_mover_plano_z)
        self.marca_relieve_3d = QtWidgets.QCheckBox("Relieve 3D del potencial")
        self.marca_relieve_3d.setChecked(True)
        self.marca_relieve_3d.setToolTip("Eleva o hunde la superficie según el potencial eléctrico.")
        self.marca_relieve_3d.toggled.connect(lambda _=None: self.ajustes_modificados.emit())
        self.boton_reiniciar_camara = QtWidgets.QPushButton("Reiniciar cámara 3D")
        self.boton_reiniciar_camara.clicked.connect(self.camara_reiniciar_solicitada.emit)
        capa_3d.addWidget(self.etiqueta_plano_z)
        capa_3d.addWidget(self.deslizador_plano_z)
        capa_3d.addWidget(self.marca_relieve_3d)
        capa_3d.addWidget(self.boton_reiniciar_camara)
        self.grupo_3d.setVisible(False)
        capa.addWidget(self.grupo_3d)

        self.boton_avanzado = QtWidgets.QToolButton()
        self.boton_avanzado.setText("Opciones avanzadas")
        self.boton_avanzado.setCheckable(True)
        self.boton_avanzado.setToolButtonStyle(QtCore.Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.boton_avanzado.setArrowType(QtCore.Qt.ArrowType.RightArrow)
        capa.addWidget(self.boton_avanzado)

        self.opciones_avanzadas = QtWidgets.QWidget()
        capa_avanzada = QtWidgets.QVBoxLayout(self.opciones_avanzadas)
        capa_avanzada.setContentsMargins(12, 0, 0, 0)
        self.deslizador_lineas = QtWidgets.QSlider(QtCore.Qt.Orientation.Horizontal)
        self.deslizador_lineas.setRange(4, 32)
        self.deslizador_lineas.setValue(12)
        self.deslizador_lineas.valueChanged.connect(lambda _=None: self.ajustes_modificados.emit())
        capa_avanzada.addWidget(QtWidgets.QLabel("Densidad de líneas de campo"))
        capa_avanzada.addWidget(self.deslizador_lineas)
        self.selector_resolucion = QtWidgets.QComboBox()
        for texto, columnas in (("Baja (200)", 200), ("Media (320)", 320), ("Alta (480)", 480)):
            self.selector_resolucion.addItem(texto, columnas)
        self.selector_resolucion.setCurrentIndex(1)
        self.selector_resolucion.currentIndexChanged.connect(lambda _=None: self.ajustes_modificados.emit())
        capa_avanzada.addWidget(QtWidgets.QLabel("Resolución del mapa"))
        capa_avanzada.addWidget(self.selector_resolucion)
        self.opciones_avanzadas.setVisible(False)
        self.boton_avanzado.toggled.connect(self.opciones_avanzadas.setVisible)
        self.boton_avanzado.toggled.connect(
            lambda expandido: self.boton_avanzado.setArrowType(
                QtCore.Qt.ArrowType.DownArrow if expandido else QtCore.Qt.ArrowType.RightArrow
            )
        )
        capa.addWidget(self.opciones_avanzadas)

        self.etiqueta_ayuda = QtWidgets.QLabel(_AYUDA_2D)
        self.etiqueta_ayuda.setStyleSheet("color: #8a8f98;")
        self.etiqueta_ayuda.setWordWrap(True)
        capa.addWidget(self.etiqueta_ayuda)
        capa.addStretch(1)

    def _al_cambiar_modo(self, activo_3d):
        self.grupo_3d.setVisible(activo_3d)
        self.etiqueta_z.setVisible(activo_3d)
        self.caja_z.setVisible(activo_3d)
        self.etiqueta_ayuda.setText(_AYUDA_3D if activo_3d else _AYUDA_2D)
        self.modo_vista_modificado.emit(activo_3d)

    def establecer_modo_3d(self, activo_3d):
        boton = self.boton_modo_3d if activo_3d else self.boton_modo_2d
        if not boton.isChecked():
            boton.setChecked(True)

    def _al_mover_plano_z(self, valor):
        z = valor / 10.0
        self.etiqueta_plano_z.setText(f"Plano de potencial: z = {z:+.1f} m")
        self.ajustes_modificados.emit()

    def _actualizar_descripcion_preset(self, nombre):
        self.descripcion_preset.setText(DESCRIPCIONES_PRESETS[nombre])

    def ajustes(self):
        return Ajustes(
            mostrar_potencial=self.marca_potencial.isChecked(),
            mostrar_lineas=self.marca_lineas.isChecked(),
            animar_flujo=self.marca_flujo.isChecked(),
            mostrar_equipotenciales=self.marca_equipotenciales.isChecked(),
            lineas_base=self.deslizador_lineas.value(),
            columnas=int(self.selector_resolucion.currentData()),
            plano_z=self.deslizador_plano_z.value() / 10.0,
            relieve_3d=self.marca_relieve_3d.isChecked(),
        )

    def mostrar_carga(self, valor_uc, z=None):
        self.caja_carga.blockSignals(True)
        self.caja_z.blockSignals(True)
        if valor_uc is None:
            self.caja_carga.setEnabled(False)
            self.caja_carga.setValue(0.0)
            self.caja_z.setEnabled(False)
            self.caja_z.setValue(0.0)
        else:
            self.caja_carga.setEnabled(True)
            self.caja_carga.setValue(valor_uc)
            self.caja_z.setEnabled(True)
            self.caja_z.setValue(0.0 if z is None else float(z))
        self.caja_carga.blockSignals(False)
        self.caja_z.blockSignals(False)

    def mostrar_historial(self, puede_deshacer, puede_rehacer):
        self.boton_deshacer.setEnabled(puede_deshacer)
        self.boton_rehacer.setEnabled(puede_rehacer)

    def mostrar_sonda_fijada(self, activa):
        self.boton_quitar_sonda.setEnabled(activa)

    def mostrar_modo_sonda(self, activo):
        self.boton_sonda.setText("Modo sonda activo: clic en plano" if activo else "Colocar sonda en el plano")
