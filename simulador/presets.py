import numpy as np


def carga_positiva():
    return [(0.0, 0.0, 5.0)]


def carga_negativa():
    return [(0.0, 0.0, -5.0)]


def dipolo():
    return [(-2.0, 0.0, 5.0), (2.0, 0.0, -5.0)]


def dipolo_vertical():
    return [(0.0, 2.0, 5.0), (0.0, -2.0, -5.0)]


def dos_cargas_iguales():
    return [(-2.5, 0.0, 5.0), (2.5, 0.0, 5.0)]


def triangulo():
    return [(-2.0, -1.15, 5.0), (2.0, -1.15, 5.0), (0.0, 2.31, -5.0)]


def cuadrupolo():
    return [(-2.0, 2.0, 5.0), (2.0, 2.0, -5.0), (2.0, -2.0, 5.0), (-2.0, -2.0, -5.0)]


def placas_paralelas():
    xs = np.linspace(-4.0, 4.0, 9)
    superior = [(float(x), 2.5, 2.0) for x in xs]
    inferior = [(float(x), -2.5, -2.0) for x in xs]
    return superior + inferior


def anillo():
    angulos = np.linspace(0.0, 2.0 * np.pi, 8, endpoint=False)
    anillo_cargas = [(float(3.0 * np.cos(a)), float(3.0 * np.sin(a)), 3.0) for a in angulos]
    return anillo_cargas + [(0.0, 0.0, -12.0)]


def tetraedro_3d():
    r = 2.2
    return [
        (r, r, r, 5.0),
        (-r, -r, r, 5.0),
        (-r, r, -r, -5.0),
        (r, -r, -r, -5.0),
    ]


def cubo_alternado_3d():
    a = 2.0
    cargas = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                signo = 1.0 if (sx * sy * sz) > 0 else -1.0
                cargas.append((sx * a, sy * a, sz * a, 4.0 * signo))
    return cargas


def dipolo_3d():
    return [(-2.0, -1.0, 1.8, 5.0), (2.0, 1.0, -1.8, -5.0)]


def anillo_eje_z_3d():
    angulos = np.linspace(0.0, 2.0 * np.pi, 8, endpoint=False)
    anillo_cargas = [(float(3.0 * np.cos(a)), float(3.0 * np.sin(a)), 0.0, 2.5) for a in angulos]
    return anillo_cargas + [(0.0, 0.0, 2.6, -8.0), (0.0, 0.0, -2.6, -8.0)]


def aleatorio():
    generador = np.random.default_rng()
    n = int(generador.integers(3, 8))
    return [
        (
            float(generador.uniform(-6.5, 6.5)),
            float(generador.uniform(-3.8, 3.8)),
            float(generador.choice([-1, 1]) * generador.uniform(2.0, 10.0)),
        )
        for _ in range(n)
    ]


PRESETS = {
    "Carga positiva aislada": carga_positiva,
    "Carga negativa aislada": carga_negativa,
    "Dipolo": dipolo,
    "Dipolo vertical": dipolo_vertical,
    "Dos cargas iguales": dos_cargas_iguales,
    "Triángulo de cargas": triangulo,
    "Cuadrupolo": cuadrupolo,
    "Placas paralelas": placas_paralelas,
    "Anillo de cargas": anillo,
    "Dipolo inclinado (3D)": dipolo_3d,
    "Tetraedro (3D)": tetraedro_3d,
    "Cubo alternado (3D)": cubo_alternado_3d,
    "Anillo con eje Z (3D)": anillo_eje_z_3d,
    "Aleatorio": aleatorio,
}

DESCRIPCIONES_PRESETS = {
    "Carga positiva aislada": "Una carga positiva: observa el campo radial y el potencial alrededor de ella.",
    "Carga negativa aislada": "Una carga negativa: compara el sentido del campo con el de una carga positiva.",
    "Dipolo": "Dos cargas opuestas en horizontal; explora la simetría y las líneas entre ellas.",
    "Dipolo vertical": "El mismo dipolo orientado verticalmente para comparar cómo cambia la vista.",
    "Dos cargas iguales": "Dos cargas positivas: observa la región de campo débil entre ellas.",
    "Triángulo de cargas": "Tres cargas en los vértices de un triángulo: dos positivas y una negativa.",
    "Cuadrupolo": "Cuatro cargas alternadas en las esquinas de un cuadrado.",
    "Placas paralelas": "Dos filas de cargas opuestas que aproximan un campo entre placas.",
    "Anillo de cargas": "Ocho cargas positivas alrededor de una carga negativa en el centro.",
    "Dipolo inclinado (3D)": "Dos cargas opuestas a distinta altura z para explorar el campo espacial en 3D.",
    "Tetraedro (3D)": "Cuatro cargas (dos positivas y dos negativas) en los vértices de un tetraedro regular.",
    "Cubo alternado (3D)": "Ocho cargas alternadas en los vértices de un cubo formando un octupolo 3D.",
    "Anillo con eje Z (3D)": "Anillo positivo en el plano xy con dos cargas negativas en el eje vertical z.",
    "Aleatorio": "Genera una distribución nueva de cargas positivas y negativas.",
}
