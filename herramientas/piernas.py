"""Segunda pose de carrera: espeja solo las piernas, alineadas por su centro de masa."""
import sys
import numpy as np
from PIL import Image
origen, destino, corte = sys.argv[1], sys.argv[2], float(sys.argv[3])
img = np.array(Image.open(origen).convert("RGBA"))
alto = img.shape[0]
y = int(alto * corte)
piernas = img[y:]
espejo = piernas[:, ::-1]
def centro(a):
    cols = a[:, :, 3].sum(axis=0)
    return (cols * np.arange(len(cols))).sum() / cols.sum()
# la fila de la cadera: alinear el centro de las primeras filas de piernas
banda = slice(0, max(4, int(alto * 0.06)))
dx = int(round(centro(piernas[banda]) - centro(espejo[banda])))
espejo = np.roll(espejo, dx, axis=1)
salida = img.copy()
salida[y:] = espejo
Image.fromarray(salida).save(destino)
print("desplazamiento", dx)
