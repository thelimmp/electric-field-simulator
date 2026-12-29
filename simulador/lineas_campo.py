import numpy as np

from .constantes import DOMINIO, DOMINIO_3D, K_COULOMB, MICROCULOMB, SUAVIZADO

RADIO_SEMILLA = 0.18
RADIO_SEMILLA_3D = 0.24
RADIO_ABSORCION = 0.10
RADIO_ABSORCION_3D = 0.16
CAMPO_MINIMO = 1e-2
_ANGULO_DORADO = np.pi * (3.0 - np.sqrt(5.0))


def _semillas(posiciones, valores, lineas_base):
    maximo = float(np.max(np.abs(valores)))
    if maximo <= 0.0:
        return np.zeros((0, 2)), np.zeros(0)
    puntos, signos = [], []
    for (x, y), valor in zip(posiciones, valores):
        if valor == 0.0:
            continue
        n = max(4, int(round(lineas_base * abs(valor) / maximo)))
        angulos = 2.0 * np.pi * (np.arange(n) + 0.5) / n
        puntos.append(np.column_stack((x + RADIO_SEMILLA * np.cos(angulos), y + RADIO_SEMILLA * np.sin(angulos))))
        signos.append(np.full(n, np.sign(valor)))
    if not puntos:
        return np.zeros((0, 2)), np.zeros(0)
    return np.vstack(puntos), np.concatenate(signos)


def _semillas_3d(posiciones, valores, lineas_base):
    maximo = float(np.max(np.abs(valores)))
    if maximo <= 0.0:
        return np.zeros((0, 3)), np.zeros(0)
    puntos, signos = [], []
    for (x, y, z), valor in zip(posiciones, valores):
        if valor == 0.0:
            continue
        n = max(6, int(round(lineas_base * abs(valor) / maximo)))
        indices = np.arange(n, dtype=np.float64)
        uz = 1.0 - 2.0 * (indices + 0.5) / n
        radio_xy = np.sqrt(np.maximum(0.0, 1.0 - uz * uz))
        theta = _ANGULO_DORADO * indices
        ux = radio_xy * np.cos(theta)
        uy = radio_xy * np.sin(theta)
        pts = np.column_stack(
            (
                x + RADIO_SEMILLA_3D * ux,
                y + RADIO_SEMILLA_3D * uy,
                z + RADIO_SEMILLA_3D * uz,
            )
        )
        puntos.append(pts)
        signos.append(np.full(n, np.sign(valor)))
    if not puntos:
        return np.zeros((0, 3)), np.zeros(0)
    return np.vstack(puntos), np.concatenate(signos)


def _direccion_2d(px, py, q, suav2, x, y, signo):
    dx = x[:, None] - px[None, :]
    dy = y[:, None] - py[None, :]
    r2 = dx * dx + dy * dy + suav2
    inv_r = 1.0 / np.sqrt(r2)
    factor = (q[None, :] * inv_r) / r2
    ex = (factor * dx).sum(axis=1)
    ey = (factor * dy).sum(axis=1)
    modulo = np.hypot(ex, ey)
    inv_mod = signo / np.maximum(modulo, 1e-12)
    return ex * inv_mod, ey * inv_mod, modulo


def trazar_lineas_segmentos(
    posiciones, valores, lineas_base=12, paso=0.06, max_pasos=500, dominio=DOMINIO, orden=4
):
    if len(valores) == 0:
        return [], np.zeros(0)

    posiciones = np.asarray(posiciones, dtype=np.float64)
    valores = np.asarray(valores, dtype=np.float64)
    semillas, signos = _semillas(posiciones, valores, lineas_base)
    total = semillas.shape[0]
    if total == 0:
        return [], np.zeros(0)

    x0, x1, y0, y1 = dominio
    margen = 0.5
    lim_x0, lim_x1 = x0 - margen, x1 + margen
    lim_y0, lim_y1 = y0 - margen, y1 + margen

    px = np.ascontiguousarray(posiciones[:, 0])
    py = np.ascontiguousarray(posiciones[:, 1])
    q = np.ascontiguousarray(valores * (MICROCULOMB * K_COULOMB))
    suav2 = SUAVIZADO * SUAVIZADO
    radio_abs2 = RADIO_ABSORCION * RADIO_ABSORCION
    medio_paso = 0.5 * paso
    sexto_paso = paso / 6.0

    trayectoria = np.empty((max_pasos + 1, total, 2), dtype=np.float64)
    trayectoria[0] = semillas
    longitudes = np.ones(total, dtype=np.int32)

    indices = np.arange(total, dtype=np.int32)
    x = semillas[:, 0].copy()
    y = semillas[:, 1].copy()
    s = signos.copy()

    for k in range(max_pasos):
        if indices.size == 0:
            break

        k1x, k1y, modulo = _direccion_2d(px, py, q, suav2, x, y, s)
        if orden == 2:
            k2x, k2y, _ = _direccion_2d(px, py, q, suav2, x + medio_paso * k1x, y + medio_paso * k1y, s)
            nx = x + paso * k2x
            ny = y + paso * k2y
        else:
            k2x, k2y, _ = _direccion_2d(px, py, q, suav2, x + medio_paso * k1x, y + medio_paso * k1y, s)
            k3x, k3y, _ = _direccion_2d(px, py, q, suav2, x + medio_paso * k2x, y + medio_paso * k2y, s)
            k4x, k4y, _ = _direccion_2d(px, py, q, suav2, x + paso * k3x, y + paso * k3y, s)
            nx = x + sexto_paso * (k1x + 2.0 * k2x + 2.0 * k3x + k4x)
            ny = y + sexto_paso * (k1y + 2.0 * k2y + 2.0 * k3y + k4y)

        trayectoria[k + 1, indices, 0] = nx
        trayectoria[k + 1, indices, 1] = ny
        longitudes[indices] = k + 2

        fuera = (nx < lim_x0) | (nx > lim_x1) | (ny < lim_y0) | (ny > lim_y1)
        dist2 = (nx[:, None] - px[None, :]) ** 2 + (ny[:, None] - py[None, :]) ** 2
        absorbido = dist2.min(axis=1) < radio_abs2
        debil = modulo < CAMPO_MINIMO
        mantener = ~(fuera | absorbido | debil)

        if not mantener.all():
            indices = indices[mantener]
            x = nx[mantener]
            y = ny[mantener]
            s = s[mantener]
        else:
            x = nx
            y = ny

    segmentos = [trayectoria[: longitudes[i], i, :] for i in range(total)]
    return segmentos, signos


def empaquetar_segmentos_2d(segmentos):
    if not segmentos:
        return np.zeros((0, 2), dtype=np.float64)
    total_pts = sum(len(seg) + 1 for seg in segmentos)
    salida = np.empty((total_pts, 2), dtype=np.float64)
    cursor = 0
    for seg in segmentos:
        n = len(seg)
        salida[cursor : cursor + n] = seg
        salida[cursor + n] = np.nan
        cursor += n + 1
    return salida


def trazar_lineas(posiciones, valores, lineas_base=12, paso=0.06, max_pasos=500, dominio=DOMINIO):
    segmentos, _ = trazar_lineas_segmentos(posiciones, valores, lineas_base, paso, max_pasos, dominio)
    return empaquetar_segmentos_2d(segmentos)


def _direccion_3d(px, py, pz, q, suav2, x, y, z, signo):
    dx = x[:, None] - px[None, :]
    dy = y[:, None] - py[None, :]
    dz = z[:, None] - pz[None, :]
    r2 = dx * dx + dy * dy + dz * dz + suav2
    inv_r = 1.0 / np.sqrt(r2)
    factor = (q[None, :] * inv_r) / r2
    ex = (factor * dx).sum(axis=1)
    ey = (factor * dy).sum(axis=1)
    ez = (factor * dz).sum(axis=1)
    modulo = np.sqrt(ex * ex + ey * ey + ez * ez)
    inv_mod = signo / np.maximum(modulo, 1e-12)
    return ex * inv_mod, ey * inv_mod, ez * inv_mod, modulo


def trazar_lineas_3d(
    posiciones, valores, lineas_base=14, paso=0.10, max_pasos=320, dominio=DOMINIO_3D, orden=4
):
    if len(valores) == 0:
        return [], np.zeros(0)

    posiciones = np.asarray(posiciones, dtype=np.float64)
    valores = np.asarray(valores, dtype=np.float64)
    semillas, signos = _semillas_3d(posiciones, valores, lineas_base)
    total = semillas.shape[0]
    if total == 0:
        return [], np.zeros(0)

    x0, x1, y0, y1, z0, z1 = dominio
    margen = 0.6
    lim_x0, lim_x1 = x0 - margen, x1 + margen
    lim_y0, lim_y1 = y0 - margen, y1 + margen
    lim_z0, lim_z1 = z0 - margen, z1 + margen

    px = np.ascontiguousarray(posiciones[:, 0])
    py = np.ascontiguousarray(posiciones[:, 1])
    pz = np.ascontiguousarray(posiciones[:, 2])
    q = np.ascontiguousarray(valores * (MICROCULOMB * K_COULOMB))
    suav2 = SUAVIZADO * SUAVIZADO
    radio_abs2 = RADIO_ABSORCION_3D * RADIO_ABSORCION_3D
    medio_paso = 0.5 * paso
    sexto_paso = paso / 6.0

    trayectoria = np.empty((max_pasos + 1, total, 3), dtype=np.float32)
    trayectoria[0] = semillas.astype(np.float32)
    longitudes = np.ones(total, dtype=np.int32)

    indices = np.arange(total, dtype=np.int32)
    x = semillas[:, 0].copy()
    y = semillas[:, 1].copy()
    z = semillas[:, 2].copy()
    s = signos.copy()

    for k in range(max_pasos):
        if indices.size == 0:
            break

        k1x, k1y, k1z, modulo = _direccion_3d(px, py, pz, q, suav2, x, y, z, s)
        if orden == 2:
            k2x, k2y, k2z, _ = _direccion_3d(
                px, py, pz, q, suav2, x + medio_paso * k1x, y + medio_paso * k1y, z + medio_paso * k1z, s
            )
            nx = x + paso * k2x
            ny = y + paso * k2y
            nz = z + paso * k2z
        else:
            k2x, k2y, k2z, _ = _direccion_3d(
                px, py, pz, q, suav2, x + medio_paso * k1x, y + medio_paso * k1y, z + medio_paso * k1z, s
            )
            k3x, k3y, k3z, _ = _direccion_3d(
                px, py, pz, q, suav2, x + medio_paso * k2x, y + medio_paso * k2y, z + medio_paso * k2z, s
            )
            k4x, k4y, k4z, _ = _direccion_3d(
                px, py, pz, q, suav2, x + paso * k3x, y + paso * k3y, z + paso * k3z, s
            )
            nx = x + sexto_paso * (k1x + 2.0 * k2x + 2.0 * k3x + k4x)
            ny = y + sexto_paso * (k1y + 2.0 * k2y + 2.0 * k3y + k4y)
            nz = z + sexto_paso * (k1z + 2.0 * k2z + 2.0 * k3z + k4z)

        trayectoria[k + 1, indices, 0] = nx
        trayectoria[k + 1, indices, 1] = ny
        trayectoria[k + 1, indices, 2] = nz
        longitudes[indices] = k + 2

        fuera = (
            (nx < lim_x0)
            | (nx > lim_x1)
            | (ny < lim_y0)
            | (ny > lim_y1)
            | (nz < lim_z0)
            | (nz > lim_z1)
        )
        dist2 = (
            (nx[:, None] - px[None, :]) ** 2
            + (ny[:, None] - py[None, :]) ** 2
            + (nz[:, None] - pz[None, :]) ** 2
        )
        absorbido = dist2.min(axis=1) < radio_abs2
        debil = modulo < CAMPO_MINIMO
        mantener = ~(fuera | absorbido | debil)

        if not mantener.all():
            indices = indices[mantener]
            x = nx[mantener]
            y = ny[mantener]
            z = nz[mantener]
            s = s[mantener]
        else:
            x = nx
            y = ny
            z = nz

    segmentos = [trayectoria[: longitudes[i], i, :] for i in range(total)]
    return segmentos, signos


def empaquetar_pares_gl(segmentos):
    total_pares = sum(max(0, len(seg) - 1) for seg in segmentos)
    if total_pares == 0:
        return np.zeros((0, 3), dtype=np.float32)
    pares = np.empty((total_pares * 2, 3), dtype=np.float32)
    cursor = 0
    for seg in segmentos:
        n = len(seg) - 1
        if n <= 0:
            continue
        pares[cursor : cursor + 2 * n : 2] = seg[:-1]
        pares[cursor + 1 : cursor + 2 * n : 2] = seg[1:]
        cursor += 2 * n
    return pares
