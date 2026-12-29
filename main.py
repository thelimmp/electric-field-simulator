import sys

import pyqtgraph as pg
from pyqtgraph.Qt import QtGui, QtWidgets

from simulador.interfaz.ventana import VentanaPrincipal


def configurar_tema(aplicacion):
    aplicacion.setStyle("Fusion")
    paleta = QtGui.QPalette()
    colores = {
        QtGui.QPalette.ColorRole.Window: "#1b1f26",
        QtGui.QPalette.ColorRole.WindowText: "#e6e9ef",
        QtGui.QPalette.ColorRole.Base: "#14161a",
        QtGui.QPalette.ColorRole.AlternateBase: "#222832",
        QtGui.QPalette.ColorRole.ToolTipBase: "#222832",
        QtGui.QPalette.ColorRole.ToolTipText: "#f3f6fb",
        QtGui.QPalette.ColorRole.Text: "#e6e9ef",
        QtGui.QPalette.ColorRole.Button: "#252c36",
        QtGui.QPalette.ColorRole.ButtonText: "#e6e9ef",
        QtGui.QPalette.ColorRole.Highlight: "#2867c7",
        QtGui.QPalette.ColorRole.HighlightedText: "#ffffff",
    }
    for rol, color in colores.items():
        paleta.setColor(rol, QtGui.QColor(color))
    paleta.setColor(QtGui.QPalette.ColorGroup.Disabled, QtGui.QPalette.ColorRole.Text, QtGui.QColor("#858d9a"))
    aplicacion.setPalette(paleta)


def principal():
    pg.setConfigOptions(antialias=True, imageAxisOrder="col-major", background="#14161a", foreground="#cfd3da")
    aplicacion = QtWidgets.QApplication(sys.argv)
    configurar_tema(aplicacion)
    ventana = VentanaPrincipal()
    ventana.show()
    sys.exit(aplicacion.exec())


if __name__ == "__main__":
    principal()
