"""Quita el fondo verde de cada imagen y guarda cada figura en su propio PNG.

Uso: python herramientas/recortar.py <carpeta_entrada> <carpeta_salida> [umbral]
Subir el umbral (p. ej. 215) cuando la figura tambien tiene verde, como el tren de la Linea 1.
Necesita opencv-python y numpy.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

AREA_MINIMA = 4000      # descarta manchas sueltas


def recortar(archivo, salida, umbral=170):
    im = cv2.imread(str(archivo)).astype(int)
    b, g, r = im[..., 0], im[..., 1], im[..., 2]
    verde = (g > umbral) & (g > r + 90) & (g > b + 90)
    alfa = np.where(verde, 0, 255).astype(np.uint8)
    alfa = cv2.erode(alfa, np.ones((3, 3), np.uint8))      # el borde de 1 px suele quedar verdoso
    if umbral == 170:                                      # si la figura es verde, no se toca su color
        im[..., 1] = np.minimum(g, np.maximum(r, b) + 10)  # quita el reflejo verde del fondo
    n, etiquetas, datos, _ = cv2.connectedComponentsWithStats((alfa > 0).astype(np.uint8), 8)
    piezas = [i for i in range(1, n) if datos[i, cv2.CC_STAT_AREA] > AREA_MINIMA]
    piezas.sort(key=lambda i: datos[i, cv2.CC_STAT_LEFT])
    for k, i in enumerate(piezas):
        x, y, w, h = datos[i, :4]
        mascara = ((etiquetas == i) * 255).astype(np.uint8)
        rgba = np.dstack([im.astype(np.uint8), np.minimum(alfa, mascara)])[y:y + h, x:x + w]
        cv2.imwrite(str(salida / f"{archivo.stem}_{k}.png"), rgba)
    return len(piezas)


if __name__ == "__main__":
    entrada, salida = Path(sys.argv[1]), Path(sys.argv[2])
    umbral = int(sys.argv[3]) if len(sys.argv) > 3 else 170
    salida.mkdir(exist_ok=True)
    for archivo in sorted(entrada.glob("*.png")):
        print(archivo.stem, recortar(archivo, salida, umbral))
