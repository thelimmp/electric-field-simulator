from functools import lru_cache

import numpy as np

from .constantes import K_COULOMB, MICROCULOMB, SUAVIZADO


@lru_cache(maxsize=16)
def malla_regular(dominio, columnas, dtype=np.float64):
    x0, x1, y0, y1 = dominio
    filas = max(2, int(round(columnas * (y1 - y0) / (x1 - x0))))
    xs = (x0 + (np.arange(columnas, dtype=dtype) + dtype(0.5)) * dtype((x1 - x0) / columnas))
    ys = (y0 + (np.arange(filas, dtype=dtype) + dtype(0.5)) * dtype((y1 - y0) / filas))
    mx, my = np.meshgrid(xs, ys, indexing="ij")
    mx = np.ascontiguousarray(mx, dtype=dtype)
    my = np.ascontiguousarray(my, dtype=dtype)
    mx.flags.writeable = False
    my.flags.writeable = False
    return mx, my


def evaluar(x, y, posiciones, valores_uc, suavizado=SUAVIZADO):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if posiciones.shape[0] == 0:
        cero = np.zeros_like(x)
        return cero, cero.copy(), cero.copy()
    q = valores_uc * (MICROCULOMB * K_COULOMB)
    dx = x[..., None] - posiciones[:, 0]
    dy = y[..., None] - posiciones[:, 1]
    r2 = dx * dx + dy * dy + suavizado * suavizado
    inv_r = 1.0 / np.sqrt(r2)
    potencial = (q * inv_r).sum(axis=-1)
    factor = q * inv_r / r2
    campo_x = (factor * dx).sum(axis=-1)
    campo_y = (factor * dy).sum(axis=-1)
    return potencial, campo_x, campo_y


def evaluar_potencial(x, y, posiciones, valores_uc, suavizado=SUAVIZADO, dtype=np.float32):
    x = np.asarray(x, dtype=dtype)
    y = np.asarray(y, dtype=dtype)
    potencial = np.zeros(x.shape, dtype=dtype)
    n_cargas = posiciones.shape[0]
    if n_cargas == 0:
        return potencial

    q = (np.asarray(valores_uc, dtype=np.float64) * (MICROCULOMB * K_COULOMB)).astype(dtype)
    suav2 = dtype(suavizado * suavizado)
    dx = np.empty_like(potencial)
    dy = np.empty_like(potencial)

    for i in range(n_cargas):
        np.subtract(x, dtype(posiciones[i, 0]), out=dx)
        np.subtract(y, dtype(posiciones[i, 1]), out=dy)
        np.multiply(dx, dx, out=dx)
        np.multiply(dy, dy, out=dy)
        dx += dy
        dx += suav2
        np.sqrt(dx, out=dx)
        np.divide(q[i], dx, out=dx)
        potencial += dx

    return potencial


def evaluar_3d(x, y, z, posiciones, valores_uc, suavizado=SUAVIZADO):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    z = np.asarray(z, dtype=np.float64)
    if posiciones.shape[0] == 0:
        cero = np.zeros_like(x)
        return cero, cero.copy(), cero.copy(), cero.copy()

    q = np.asarray(valores_uc, dtype=np.float64) * (MICROCULOMB * K_COULOMB)
    dx = x[..., None] - posiciones[:, 0]
    dy = y[..., None] - posiciones[:, 1]
    dz = z[..., None] - posiciones[:, 2]
    r2 = dx * dx + dy * dy + dz * dz + suavizado * suavizado
    inv_r = 1.0 / np.sqrt(r2)
    potencial = (q * inv_r).sum(axis=-1)
    factor = q * inv_r / r2
    campo_x = (factor * dx).sum(axis=-1)
    campo_y = (factor * dy).sum(axis=-1)
    campo_z = (factor * dz).sum(axis=-1)
    return potencial, campo_x, campo_y, campo_z


def evaluar_potencial_plano_3d(x, y, z_plano, posiciones_3d, valores_uc, suavizado=SUAVIZADO, dtype=np.float32):
    x = np.asarray(x, dtype=dtype)
    y = np.asarray(y, dtype=dtype)
    potencial = np.zeros(x.shape, dtype=dtype)
    n_cargas = posiciones_3d.shape[0]
    if n_cargas == 0:
        return potencial

    q = (np.asarray(valores_uc, dtype=np.float64) * (MICROCULOMB * K_COULOMB)).astype(dtype)
    suav2 = float(suavizado * suavizado)
    z0 = float(z_plano)
    dx = np.empty_like(potencial)
    dy = np.empty_like(potencial)

    for i in range(n_cargas):
        dz = z0 - float(posiciones_3d[i, 2])
        offset = dtype(dz * dz + suav2)
        np.subtract(x, dtype(posiciones_3d[i, 0]), out=dx)
        np.subtract(y, dtype(posiciones_3d[i, 1]), out=dy)
        np.multiply(dx, dx, out=dx)
        np.multiply(dy, dy, out=dy)
        dx += dy
        dx += offset
        np.sqrt(dx, out=dx)
        np.divide(q[i], dx, out=dx)
        potencial += dx

    return potencial


def escala_potencial(valores_uc):
    if valores_uc.size == 0:
        return 0.0
    return float(K_COULOMB * MICROCULOMB * np.max(np.abs(valores_uc)))


def normalizar_potencial(potencial, escala):
    if escala <= 0.0:
        return np.zeros_like(potencial)
    dtype = potencial.dtype
    normalizado = np.arcsinh(potencial / dtype.type(escala))
    normalizado /= dtype.type(1.8)
    np.clip(normalizado, dtype.type(-1.0), dtype.type(1.0), out=normalizado)
    return normalizado
