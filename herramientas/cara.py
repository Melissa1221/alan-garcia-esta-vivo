"""Recorta una cara en un cuadrado con borde blanco, como una foto pegada.

Uso: python herramientas/cara.py <foto> <salida.png> <cx> <cy> <lado>
(cx, cy) es el centro de la cara en la foto y lado el tamano del cuadrado.
Necesita pillow.
"""
import sys

from PIL import Image, ImageOps

foto, salida = sys.argv[1], sys.argv[2]
cx, cy, lado = (int(v) for v in sys.argv[3:6])
mitad = lado // 2
img = Image.open(foto).convert("RGB").crop((cx - mitad, cy - mitad, cx + mitad, cy + mitad))
ImageOps.expand(img, border=max(4, lado // 25), fill="white").save(salida)
