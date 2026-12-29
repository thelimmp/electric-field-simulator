from dataclasses import dataclass


@dataclass
class CargaPuntual:
    identificador: int
    x: float
    y: float
    valor_uc: float
    z: float = 0.0
