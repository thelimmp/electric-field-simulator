from dataclasses import dataclass


@dataclass
class Ajustes:
    mostrar_potencial: bool = True
    mostrar_lineas: bool = True
    animar_flujo: bool = True
    mostrar_equipotenciales: bool = True
    lineas_base: int = 12
    columnas: int = 320
    plano_z: float = 0.0
    relieve_3d: bool = True
