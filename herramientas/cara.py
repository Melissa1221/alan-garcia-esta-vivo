"""Recorta una cara en ovalo con borde blanco, como una foto pegada.

Uso: python herramientas/cara.py <foto> <salida.png> <cx> <cy> <rx> <ry>
(cx, cy) es el centro de la cara en la foto; rx, ry los radios del ovalo.
Necesita pillow.
"""
import sys

from PIL import Image, ImageDraw, ImageFilter

foto, salida = sys.argv[1], sys.argv[2]
cx, cy, rx, ry = (int(v) for v in sys.argv[3:7])
borde = max(4, rx // 12)

img = Image.open(foto).convert("RGBA").crop((cx - rx, cy - ry, cx + rx, cy + ry))
lienzo = Image.new("RGBA", (2 * (rx + borde), 2 * (ry + borde)), (0, 0, 0, 0))
dibujo = ImageDraw.Draw(lienzo)
dibujo.ellipse((0, 0, lienzo.width - 1, lienzo.height - 1), fill=(255, 255, 255, 255))
mascara = Image.new("L", img.size, 0)
ImageDraw.Draw(mascara).ellipse((0, 0, img.width - 1, img.height - 1), fill=255)
mascara = mascara.filter(ImageFilter.GaussianBlur(1))
lienzo.paste(img, (borde, borde), mascara)
lienzo.save(salida)
