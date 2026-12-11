"""Todo lo que se ve. Solo lee el estado de partida.py, no lo cambia.

Los sprites (arte/sprites) se generaron con IA y se les quito el fondo verde;
la pista, la perspectiva y las animaciones se calculan aqui.
"""

import math
import random
from pathlib import Path

import pygame

import config as c
from dibujo_poderes import AVISOS_PODER, DibujoPoderes
from historia import ESCENAS, FOTOS, NOMBRES

SPRITES = Path(__file__).parent / "arte" / "sprites"

# Viaducto del Tren Electrico: concreto, balasto, durmientes y rieles
# Via calida y fondo frio: se separan por temperatura y por luz, sin usar los colores con significado
CONCRETO, CONCRETO_OSCURO, CONCRETO_CLARO = (226, 218, 204), (140, 128, 114), (248, 243, 232)
FUENTES = Path(__file__).parent / "arte" / "fuentes"
BALASTO, DURMIENTE, RIEL, BORDE = (128, 112, 98), (78, 56, 42), (240, 242, 250), (50, 52, 62)

# Alto en pixeles de cada obstaculo en z = 0
PIXELES_POR_PISO = 150         # alto en pantalla de una caja de alto 1, a escala 1
ALTO_COSA = {"cono": 135, "carretilla": 120, "barrera": 125, "poste": 360, "pateado": 115}
COLOR_NOMBRE = {"TU": c.AZUL, "alan_grita": c.NARANJA, "bayly": (30, 40, 110), "psiquico": (120, 40, 150)}

# color y nombre corto que se ve sobre el potenciador en la via
PREMIO = {
    "corazon": (c.ROJO, "+1 VIDA"),
    "escudo": (c.AZUL, "ESCUDO"),
    "mentira": (c.AZUL, "¡FALSO!"),
    "caballo": (c.NARANJA, "CABALLO"),
}
GRITONES = ("tia", "cobrador", "vecino")

# Frase que sale arriba al agarrar cada potenciador
AVISOS = {
    "corazon": (c.ROJO, "CORAZÓN: +1 vida"),
    "escudo": (c.AZUL, "ESCUDO: el próximo golpe no te quita vida"),
    "mentira": (c.AZUL, "¡DESMENTIDO! Alan se encoge y se confunde"),
    "quitado": (c.AZUL, "¡Le quitaste el caballo a Alan! Turbo"),
    "caballo": (c.NARANJA, "Alan agarró el caballo: se aleja y ataca más rápido"),
    **AVISOS_PODER,             # lo que hace cada poder de las cajas sorpresa
}

# Color del costado y del techo de cada tren
TRENES = {
    "verde": ((70, 125, 80), (215, 218, 222)),      # oliva: el verde de la interfaz significa "bien"
    "kitty": ((140, 185, 230), (225, 235, 248)),
    "tomas": ((40, 90, 200), (30, 30, 35)),
}

# Donde va la cara pegada en cada sprite: centro (x, y) y alto, como fraccion del sprite
CARAS = {
    "alan_corre": (0.5, 0.12, 0.3), "alan_corre2": (0.5, 0.12, 0.3), "alan_salta": (0.45, 0.13, 0.3),
    "alan_lanza": (0.43, 0.13, 0.28), "alan_patea": (0.43, 0.12, 0.26), "alan_grita": (0.51, 0.12, 0.28), "sombra": (0.51, 0.12, 0.28),
    "bayly": (0.42, 0.15, 0.32), "tia": (0.35, 0.16, 0.3), "cobrador": (0.32, 0.13, 0.3), "vecino": (0.55, 0.14, 0.3),
    "castillo": (0.52, 0.16, 0.32),
}


def suave(t):
    """Easing 3t² - 2t³: arranca y frena despacio."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Particula:
    def __init__(self, x, y, vx, vy, vida, color, tam, gravedad=900):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.vida = self.total = vida
        self.color, self.tam, self.gravedad = color, tam, gravedad


camino = {"curva": 0.0, "subida": 0.0}


def proyectar(carril, z):
    """(carril, z) de la pista -> (x, y, escala) en pantalla.

    Perspectiva: escala = FOCO / (FOCO + z), asi a mas distancia todo se ve mas chico
    y converge al horizonte.
    """
    escala = c.FOCO / (c.FOCO + z)
    x = c.ANCHO / 2 + carril * c.ANCHO_CARRIL * escala
    y = c.HORIZONTE + (c.SUELO - c.HORIZONTE) * escala
    if z > 0:       # curvas y subidas: lo lejano se desplaza con z²
        x += camino["curva"] * z * z * escala
        y -= camino["subida"] * z * z * escala
    return x, y, escala


def pixelar(img, cuanto):
    """Achica sin suavizar y vuelve a agrandar: el dibujo plano queda en bloques, como lo demas."""
    ancho, alto = img.get_size()
    chica = pygame.transform.scale(img, (ancho // cuanto, alto // cuanto))
    return pygame.transform.scale(chica, (ancho, alto))


class Imagenes:
    """Carga cada PNG una vez y guarda en cache sus versiones escaladas."""

    def __init__(self):
        self.originales = {f.stem: pygame.image.load(str(f)).convert_alpha() for f in SPRITES.glob("*.png")}
        self.originales["tren_tomas"] = pixelar(self.originales["tren_tomas"], 6)   # que combine con los voxeles
        for nombre, img in self.originales.items():
            if nombre.startswith("alan") or nombre == "sombra":     # el traje azul oscuro no se pierde en el fondo
                img.fill((30, 30, 35), special_flags=pygame.BLEND_RGB_ADD)
        castillo = self.originales["castillo"]                      # chaqueta menos naranja: naranja es Alan
        gris = pygame.transform.grayscale(castillo)
        gris.set_alpha(100)
        castillo.blit(gris, (0, 0))
        self.cache = {}

    def get(self, nombre, alto, espejo=False):
        # Cuantizar el alto de 4 en 4 px: si no, cada cuadro de un objeto que se acerca
        # crearia una version nueva y la cache creceria sin limite
        alto = max(4, int(alto) // 4 * 4)
        clave = (nombre, alto, espejo)
        if clave not in self.cache:
            img = self.originales[nombre]
            ancho = max(1, round(img.get_width() * alto / img.get_height()))
            img = pygame.transform.smoothscale(img, (ancho, alto))
            self.cache[clave] = pygame.transform.flip(img, True, False) if espejo else img
        return self.cache[clave]

    def ajustar(self, nombre, ancho, alto):
        """La imagen estirada a un rectangulo exacto (cuantizado igual que get)."""
        ancho, alto = max(4, int(ancho) // 4 * 4), max(4, int(alto) // 4 * 4)
        clave = (nombre, ancho, alto)
        if clave not in self.cache:
            self.cache[clave] = pygame.transform.smoothscale(self.originales[nombre], (ancho, alto))
        return self.cache[clave]

    def cubrir(self, nombre):
        img = self.originales[nombre]
        escala = max(c.ANCHO / img.get_width(), c.ALTO / img.get_height())
        return pygame.transform.smoothscale(img, (round(img.get_width() * escala), round(img.get_height() * escala)))


def apagar(foto):
    """La foto de fondo, un poco borrosa, oscura y gris, para que no compita con los personajes."""
    ancho, alto = foto.get_size()
    foto = pygame.transform.smoothscale(pygame.transform.smoothscale(foto, (ancho // 3, alto // 3)), (ancho, alto))
    gris = pygame.transform.grayscale(foto)
    gris.set_alpha(40)
    foto.blit(gris, (0, 0))
    foto.fill((175, 182, 198), special_flags=pygame.BLEND_RGB_MULT)    # algo mas oscura y fria
    neblina = pygame.Surface((ancho, alto))
    neblina.fill((95, 105, 125))
    neblina.set_alpha(55)
    foto.blit(neblina, (0, 0))
    return foto


def cielo():
    """Perspectiva aerea y luz en el punto de fuga: lo lejano se aclara, la mirada va hacia adelante.
    Se calcula una sola vez."""
    aire = pygame.Surface((c.ANCHO, c.ALTO), pygame.SRCALPHA)
    for y in range(120, 361):                   # bruma clara que crece hacia el horizonte
        pygame.draw.line(aire, (205, 218, 235, int(110 * (y - 120) / 240)), (0, y), (c.ANCHO, y))
    for y in range(361, 420):                   # y se apaga debajo de el
        pygame.draw.line(aire, (205, 218, 235, int(110 * (420 - y) / 60)), (0, y), (c.ANCHO, y))
    luz = pygame.Surface((c.ANCHO, c.ALTO))
    for r in range(420, 0, -6):                 # circulos concentricos, mas claros al centro
        k = 1 - r / 420
        pygame.draw.circle(luz, (int(255 * 0.27 * k), int(240 * 0.27 * k), int(205 * 0.27 * k)), (640, 360), r)
    return aire, luz


class Dibujo(DibujoPoderes):     # los poderes se dibujan en dibujo_poderes.py
    def __init__(self, pantalla):
        self.personaje = "chica"
        self.ver_cajas = False          # F1: muestra las cajas de colision
        self.vistos = set()             # eventos de la partida que ya pasaron (lo llena main.py)
        self.pantalla = pantalla
        self.lienzo = pygame.Surface((c.ANCHO, c.ALTO))
        self.img = Imagenes()
        self.fondo = apagar(self.img.cubrir("fondo"))
        self.aire, self.luz = cielo()
        self.ondas = []                 # anillos que crecen al agarrar un potenciador
        self.destello = 0.0
        # Titulos en Bungee (letras de cartel, cuadradas como los voxeles); lo chico en Atkinson
        # Hyperlegible, hecha para leerse de lejos. Las dos vienen en arte/fuentes con su licencia.
        titulos, textos = FUENTES / "Bungee-Regular.ttf", FUENTES / "AtkinsonHyperlegible-Bold.ttf"
        self.fuentes = {t: pygame.font.Font(titulos, int(t * 0.8)) if t >= 48 else pygame.font.Font(textos, t + 2)
                        for t in (22, 28, 36, 48, 64, 80, 96, 130)}
        self.temblor = self.avance = self.reloj = 0.0
        self.mensaje, self.mensaje_hasta, self.color_mensaje = "", 0.0, c.BLANCO
        self.particulas = []
        self.grito = None                   # (quien grita, desde cuando)
        self.pos_ella = (c.ANCHO / 2, c.SUELO)

    def texto(self, texto, x, y, tam=36, color=c.BLANCO, borde=True, izquierda=False):
        """Texto centrado (o desde x hacia la derecha); el borde oscuro lo hace legible sobre cualquier fondo."""
        fuente = self.fuentes[tam]
        ancla = "midleft" if izquierda else "center"
        if borde:
            sombra = fuente.render(texto, True, c.NEGRO)
            g = max(2, tam // 14)
            if tam >= 48:                       # sombra dura hacia abajo, como cartel pintado
                self.lienzo.blit(sombra, sombra.get_rect(**{ancla: (x + g, y + 2 * g + 2)}))
            for dx, dy in ((-g, 0), (g, 0), (0, -g), (0, g), (-g, -g), (g, g), (-g, g), (g, -g)):
                self.lienzo.blit(sombra, sombra.get_rect(**{ancla: (x + dx, y + dy)}))
        imagen = fuente.render(texto, True, color)
        self.lienzo.blit(imagen, imagen.get_rect(**{ancla: (x, y)}))

    def parrafo(self, texto, x, y, ancho, tam, color):
        """Texto a la izquierda con salto de linea."""
        fuente, linea, filas = self.fuentes[tam], "", []
        for palabra in texto.split():
            prueba = (linea + " " + palabra).strip()
            if fuente.size(prueba)[0] > ancho and linea:
                filas.append(linea)
                linea = palabra
            else:
                linea = prueba
        filas.append(linea)
        for i, fila in enumerate(filas):
            self.lienzo.blit(fuente.render(fila, True, color), (x, y + i * (tam + 8)))

    def caja(self, rect, relleno, borde=c.NEGRO, grueso=4):
        """Caja de esquinas rectas con sombra dura abajo a la derecha (estilo cartel, no pildora)."""
        pygame.draw.rect(self.lienzo, c.NEGRO, rect.move(5, 5), border_radius=3)
        pygame.draw.rect(self.lienzo, relleno, rect, border_radius=3)
        pygame.draw.rect(self.lienzo, borde, rect, grueso, border_radius=3)

    def panel(self, rect, color=(20, 18, 30), alfa=190, radio=4):
        capa = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(capa, (*color, alfa), capa.get_rect(), border_radius=radio)
        self.lienzo.blit(capa, rect.topleft)

    def sprite(self, nombre, x, pies, alto, espejo=False, alfa=255):
        """Dibuja con los pies en (x, pies). Devuelve la y de la cabeza."""
        img = self.img.get(nombre, alto, espejo)
        if alfa < 255:
            img = img.copy()
            img.set_alpha(alfa)
        self.rect = img.get_rect(midbottom=(x, pies))
        self.lienzo.blit(img, self.rect)
        return self.rect.top

    def pegar_cara(self, figura, cara, crece=1.0, angulo=0.0, dx=0.0, dy=0.0):
        """Pega una foto recortada sobre la cabeza del ultimo sprite dibujado."""
        fx, fy, fh = CARAS[figura]
        r = self.rect
        alto = max(8, int(r.height * fh * crece))
        img = self.img.get(cara, alto)
        if angulo:
            img = pygame.transform.rotozoom(img, angulo, 1.0)
        centro = (r.x + r.width * fx + dx, r.y + r.height * fy + dy)
        sombra = img.copy()
        sombra.fill((0, 0, 0, 90), special_flags=pygame.BLEND_RGBA_MULT)
        self.lienzo.blit(sombra, sombra.get_rect(center=(centro[0] + 5, centro[1] + 6)))
        self.caja_cara = img.get_rect(center=centro)    # para el recuadro del detector de caras
        self.lienzo.blit(img, self.caja_cara)

    def corazon(self, x, y, e, color):
        for s in (-1, 1):
            pygame.draw.circle(self.lienzo, color, (x + s * 11 * e, y - 7 * e), 13 * e)
        pygame.draw.polygon(self.lienzo, color, [(x - 23 * e, y - 1 * e), (x + 23 * e, y - 1 * e), (x, y + 26 * e)])

    def tecla(self, letra, x, y, color=c.NEGRO):
        caja = pygame.Rect(0, 0, 58 if len(letra) < 3 else 160, 58)
        caja.center = (x, y)
        pygame.draw.rect(self.lienzo, c.BLANCO, caja.inflate(6, 6), border_radius=4)
        pygame.draw.rect(self.lienzo, color, caja, border_radius=4)
        self.texto(letra, x, y + 1, 28, c.BLANCO, borde=False)

    def flecha(self, direccion, x, y, color=c.AZUL):
        """Tecla de flecha dibujada: un triangulo blanco dentro de la tecla."""
        caja = pygame.Rect(0, 0, 58, 58)
        caja.center = (x, y)
        pygame.draw.rect(self.lienzo, c.BLANCO, caja.inflate(6, 6), border_radius=4)
        pygame.draw.rect(self.lienzo, color, caja, border_radius=4)
        punta = {"izq": [(-14, 0), (10, -14), (10, 14)],
                 "der": [(14, 0), (-10, -14), (-10, 14)],
                 "arriba": [(0, -14), (-14, 10), (14, 10)]}[direccion]
        pygame.draw.polygon(self.lienzo, c.BLANCO, [(x + a, y + b) for a, b in punta])

    def controles(self, x, y):
        """Panel con las flechas y lo que hace cada una; (x, y) es la esquina de arriba a la derecha."""
        caja = pygame.Rect(0, 0, 270, 220)
        caja.topright = (x, y)
        self.panel(caja)
        for i, (direccion, que) in enumerate((("izq", "izquierda"), ("der", "derecha"), ("arriba", "saltar"))):
            fila = caja.y + 40 + i * 70
            self.flecha(direccion, caja.x + 50, fila)
            self.texto(que, caja.x + 175, fila, 28)

    def etiqueta(self, texto, x, y, color):
        ancho = self.fuentes[28].size(texto)[0] + 26
        caja = pygame.Rect(0, 0, ancho, 38)
        caja.center = (x, y)
        pygame.draw.polygon(self.lienzo, c.NEGRO, [(x - 11, y + 17), (x + 11, y + 17), (x, y + 33)])
        self.caja(caja, color, c.NEGRO, 3)
        pygame.draw.polygon(self.lienzo, color, [(x - 8, y + 16), (x + 8, y + 16), (x, y + 29)])
        self.texto(texto, x, y + 1, 28, c.BLANCO, borde=False)

    def quien(self):
        if self.personaje == "chica":
            return {"corre": ("chica_corre", "chica_corre2"), "salta": "chica_salta", "frente": "chica_frente"}
        return {"corre": ("chico_corre", "chico_corre2"), "salta": "chico_salta", "frente": "chico_frente"}

    def poner_fondo(self, fondo):
        self.lienzo.blit(fondo, ((c.ANCHO - fondo.get_width()) / 2, c.ALTO - fondo.get_height()))

    def velo(self, color, alfa):
        capa = pygame.Surface((c.ANCHO, c.ALTO), pygame.SRCALPHA)
        capa.fill((*color, alfa))
        self.lienzo.blit(capa, (0, 0))

    def escenario(self, p):
        mover = camino["curva"] * 300
        self.lienzo.blit(self.fondo, ((c.ANCHO - self.fondo.get_width()) / 2 - mover, c.ALTO - self.fondo.get_height()))
        self.lienzo.blit(self.aire, (0, 0))
        self.lienzo.blit(self.luz, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        tramos = [-12, -6, 0, 4, 9, 15, 23, 33, 46, 62, 82, 106, 135, 170]
        borde = lambda k: [proyectar(k, z)[:2] for z in tramos]
        pygame.draw.polygon(self.lienzo, BALASTO, borde(-1.6) + borde(1.6)[::-1])
        for i in range(45):                                     # durmientes: avanzan con la pista
            z = (i * 4 - self.avance) % 180 - 12
            grueso = max(2, int(14 * c.FOCO / (c.FOCO + max(z, 0))))
            for k in (-1, 0, 1):
                pygame.draw.line(self.lienzo, DURMIENTE, proyectar(k - 0.36, z)[:2], proyectar(k + 0.36, z)[:2], grueso)
        for k in (-1, 0, 1):                                    # dos rieles por carril
            for d in (-0.2, 0.2):
                pygame.draw.lines(self.lienzo, RIEL, False, borde(k + d), 5)
        # La torre se dibuja entre los bloques lejanos y los cercanos para que se tapen bien
        z_torre = self.z_torre(p)
        for lado in (-1, 1):
            pygame.draw.polygon(self.lienzo, CONCRETO_OSCURO, borde(lado * 1.6) + borde(lado * 2.1)[::-1])
            self.almenas(lado, z_torre, 999)
        if z_torre < 999:
            x, y, e = proyectar(0, z_torre)
            if p.estado == "entrando":                 # cambia de tamano cada cuadro: no pasa por la cache
                img = self.img.originales["estacion"]
                alto = int(950 * e)
                img = pygame.transform.scale(img, (int(img.get_width() * alto / img.get_height()), alto))
                self.rect = img.get_rect(midbottom=(x, y + 10 * e))
                self.lienzo.blit(img, self.rect)
            else:
                self.sprite("estacion", x, y + 10 * e, (950 * e) // 24 * 24)      # cuantizado mas grueso: es enorme
            self.cartel()
        for lado in (-1, 1):
            self.almenas(lado, -99, z_torre)

    def cartel(self):
        """Escribe BAYÓVAR en el letrero en blanco de la estacion recien dibujada."""
        r = self.rect
        tamanos = [t for t in self.fuentes if self.fuentes[t].size("BAYÓVAR")[0] < r.width * 0.33]
        if not tamanos:
            return
        self.texto("BAYÓVAR", r.centerx, r.y + r.height * 0.49, max(tamanos), (40, 40, 60), borde=False)

    def z_torre(self, p):
        """z de la torre; 999 = todavia no se ve."""
        if p.estado == "entrando":
            return 45 - 37 * suave(1 - p.entrada / c.DURA_ENTRADA)
        if p.progreso() < 0.82:
            return 999
        return 45 + (1 - p.progreso()) / 0.18 * 80

    def almenas(self, lado, desde, hasta):
        """Baranda del viaducto con desde <= z < hasta, de atras hacia adelante."""
        dentro, fuera = lado * 1.6, lado * 2.1
        for z in sorted(((i * 5 - self.avance) % 175 - 10 for i in range(35)), reverse=True):
            if not desde <= z < hasta:
                continue
            # Cubo: frente, costado y tapa, con cada esquina proyectada en z y z + fondo
            fondo = 4.0
            x1, y1, e = proyectar(dentro, z)
            x2, _, _ = proyectar(fuera, z)
            x3, y3, e3 = proyectar(dentro, z + fondo)
            x4, _, _ = proyectar(fuera, z + fondo)
            a1, a3 = 38 * e, 38 * e3
            frente = [(x1, y1), (x2, y1), (x2, y1 - a1), (x1, y1 - a1)]
            costado = [(x1, y1), (x3, y3), (x3, y3 - a3), (x1, y1 - a1)]
            tapa = [(x1, y1 - a1), (x2, y1 - a1), (x4, y3 - a3), (x3, y3 - a3)]
            borde_linea = max(1, int(3 * e))
            for cara, color in ((costado, CONCRETO_OSCURO), (tapa, CONCRETO_CLARO), (frente, CONCRETO)):
                pygame.draw.polygon(self.lienzo, color, cara)
                pygame.draw.polygon(self.lienzo, BORDE, cara, borde_linea)

    def tren(self, tren):
        """Costado y techo en perspectiva; el frente es el sprite del tren."""
        lado, techo = TRENES[tren.pintura]
        z0, z1 = max(tren.z, -3.0), tren.z + c.LARGO_TREN
        if z1 < -3:
            return
        frente = self.img.originales["tren_" + tren.pintura]
        izq, der = tren.carril - 0.45, tren.carril + 0.45
        alto = 0.9 * c.ANCHO_CARRIL * frente.get_height() / frente.get_width()

        def punto(k, z, h=0.0):
            x, y, e = proyectar(k, z)
            return x, y - h * e

        if tren.carril != 0:                                   # el costado que mira al centro
            k = der if tren.carril < 0 else izq
            costado = [punto(k, z0), punto(k, z1), punto(k, z1, alto * 0.9), punto(k, z0, alto * 0.9)]
            pygame.draw.polygon(self.lienzo, lado, costado)
            oscuro = tuple(int(v * 0.7) for v in lado)
            pygame.draw.polygon(self.lienzo, oscuro, [punto(k, z0), punto(k, z1), punto(k, z1, alto * 0.25), punto(k, z0, alto * 0.25)])
            pygame.draw.polygon(self.lienzo, BORDE, costado, 3)
            z = z0 + 1.5
            while z < z1 - 2:
                ventana = [punto(k, z, alto * 0.45), punto(k, z + 2.2, alto * 0.45), punto(k, z + 2.2, alto * 0.75), punto(k, z, alto * 0.75)]
                pygame.draw.polygon(self.lienzo, (40, 50, 70), ventana)
                z += 3.5
        arriba = [punto(izq, z0, alto * 0.9), punto(der, z0, alto * 0.9), punto(der, z1, alto * 0.9), punto(izq, z1, alto * 0.9)]
        pygame.draw.polygon(self.lienzo, techo, arriba)
        pygame.draw.polygon(self.lienzo, BORDE, arriba, 3)
        if tren.z >= -3:
            x, y, e = proyectar(tren.carril, z0)
            self.sprite("tren_" + tren.pintura, x, y + 4 * e, alto * e)

    def cosa(self, cosa):
        if cosa.tipo == "tren":
            return self.tren(cosa)
        x, y, e = proyectar(cosa.carril, cosa.z)
        if cosa.z < -2:
            return
        if cosa.tipo in PREMIO:
            conocido = cosa.tipo in self.vistos or (cosa.tipo == "caballo" and "quitado" in self.vistos)
            return self.premio(cosa.tipo, x, y, e, etiqueta=not conocido)
        if cosa.tipo == "lapiz":
            return self.lapiz(x, y, e)
        if cosa.tipo == "caja":
            return self.caja_sorpresa(x, y, e)
        if cosa.tipo == "pateado":                  # el cono que patea Alan vuela girando y te cae encima
            vuelo = 1 - cosa.z / (cosa.rapidez * c.LLEGA_PATEADO)       # 0 al patearlo, 1 al llegarte
            sube = 320 * e * math.sin(math.pi * max(0.0, min(1.0, vuelo)))   # arco: si rodara, tu personaje lo taparia
            img = pygame.transform.rotate(self.img.get("cono", ALTO_COSA["pateado"] * e), self.reloj * 500 % 360)
            return self.lienzo.blit(img, img.get_rect(center=(x, y - 55 * e - sube)))
        pygame.draw.ellipse(self.lienzo, (90, 85, 80), (x - 70 * e, y - 12 * e, 140 * e, 24 * e))
        self.sprite(cosa.tipo, x, y + 6 * e, ALTO_COSA[cosa.tipo] * e)

    def lapiz(self, x, y, e):
        """Lapiz gigante echado sobre el carril: borrador, cuerpo amarillo y punta."""
        largo, grueso = 230 * e, 46 * e
        izq, arriba = x - largo / 2, y - grueso - 4 * e
        pygame.draw.ellipse(self.lienzo, (90, 85, 80), (x - 110 * e, y - 10 * e, 220 * e, 20 * e))
        piezas = (((240, 140, 160), 0, 26), ((170, 170, 175), 26, 12), (c.AMARILLO, 38, largo / e - 78))  # borrador, metal, cuerpo
        for color, desde, ancho in piezas:
            caja = pygame.Rect(izq + desde * e, arriba, ancho * e + 1, grueso)
            pygame.draw.rect(self.lienzo, color, caja)
            abajo = caja.copy()
            abajo.height, abajo.bottom = int(grueso * 0.3), caja.bottom       # cara de abajo, a la sombra
            pygame.draw.rect(self.lienzo, tuple(int(v * 0.7) for v in color), abajo)
            pygame.draw.rect(self.lienzo, BORDE, caja, max(1, int(3 * e)))
        punta = izq + largo - 40 * e
        pygame.draw.polygon(self.lienzo, (230, 190, 140), [(punta, arriba), (punta, arriba + grueso), (punta + 40 * e, arriba + grueso / 2)])
        pygame.draw.polygon(self.lienzo, (40, 40, 45), [(punta + 26 * e, arriba + grueso * 0.32), (punta + 26 * e, arriba + grueso * 0.68),
                                                        (punta + 40 * e, arriba + grueso / 2)])

    def premio(self, tipo, x, y, e, etiqueta=True):
        color, corto = PREMIO[tipo]
        paso = int(self.reloj * 6) % 4                      # animacion en pasos, como sprite
        cy, r = y - 95 * e - (0, 6, 10, 6)[paso] * e, 50 * e
        ficha = pygame.Rect(0, 0, 2 * r, 2 * r)
        ficha.center = (x, cy)
        respaldo = ficha.inflate(*(2 * r * (0.3, 0.4, 0.45, 0.4)[paso],) * 2)   # lo que se puede agarrar resalta
        pygame.draw.rect(self.lienzo, color, respaldo, border_radius=3)
        pygame.draw.rect(self.lienzo, c.NEGRO, respaldo, max(1, int(3 * e)), border_radius=3)
        self.caja(ficha, c.BLANCO, color, max(2, int(7 * e)))
        lado = max(3, int(9 * e))                           # destello: un pixel por esquina, uno a la vez
        esquina = ((ficha.left, ficha.top), (ficha.right, ficha.top), (ficha.right, ficha.bottom), (ficha.left, ficha.bottom))[paso]
        pygame.draw.rect(self.lienzo, (255, 240, 120), (esquina[0] - lado / 2, esquina[1] - lado / 2, lado, lado))
        self.icono(tipo, x, cy, e)
        if etiqueta and e > 0.3:
            self.etiqueta_simple(corto, x, y - 20 * e, color, 22 if e < 0.7 else 28)

    def icono(self, tipo, x, y, e):
        if tipo == "corazon":
            self.corazon(x, y - 4 * e, 1.3 * e, c.ROJO)
        elif tipo == "escudo":
            puntos = [(x - 26 * e, y - 30 * e), (x + 26 * e, y - 30 * e), (x + 26 * e, y), (x, y + 32 * e), (x - 26 * e, y)]
            pygame.draw.polygon(self.lienzo, c.AZUL, puntos)
            pygame.draw.polygon(self.lienzo, c.BLANCO, puntos, max(1, int(4 * e)))
        elif tipo == "mentira":             # globo de dialogo tachado
            pygame.draw.ellipse(self.lienzo, c.AZUL, (x - 32 * e, y - 26 * e, 64 * e, 44 * e))
            pygame.draw.polygon(self.lienzo, c.AZUL, [(x - 14 * e, y + 10 * e), (x - 26 * e, y + 30 * e), (x + 2 * e, y + 14 * e)])
            grueso = max(2, int(7 * e))
            pygame.draw.line(self.lienzo, c.BLANCO, (x - 13 * e, y - 15 * e), (x + 13 * e, y + 7 * e), grueso)
            pygame.draw.line(self.lienzo, c.BLANCO, (x + 13 * e, y - 15 * e), (x - 13 * e, y + 7 * e), grueso)
        else:                               # caballo: cabeza de perfil con crin
            cafe = (140, 85, 45)
            cabeza = [(-6, -32), (10, -26), (30, 4), (30, 16), (18, 20), (4, 6), (-10, 30), (-26, 30), (-22, -12), (-14, -36)]
            pygame.draw.polygon(self.lienzo, cafe, [(x + a * e, y + b * e) for a, b in cabeza])
            pygame.draw.polygon(self.lienzo, (60, 35, 20), [(x + a * e, y + b * e) for a, b in ((-14, -36), (-22, -12), (-26, 30), (-32, 30), (-30, -20))])
            pygame.draw.circle(self.lienzo, c.NEGRO, (x + 8 * e, y - 14 * e), max(2, 4 * e))

    def etiqueta_simple(self, texto, x, y, color, tam=28):
        ancho = self.fuentes[tam].size(texto)[0] + 20
        caja = pygame.Rect(0, 0, ancho, tam + 12)
        caja.center = (x, y)
        self.caja(caja, color, c.NEGRO, 3)
        self.texto(texto, x, y + 1, tam, c.BLANCO, borde=False)

    def ella(self, p, x, y):
        figuras = self.quien()
        sube = math.sin(math.pi * (1 - p.ella.salto / c.DURA_SALTO)) * 130 if p.ella.salto > 0 else 0
        if p.combi > 0:                         # sobre el techo de la combi
            sube = self.combi(x, y + 8, 1.0)
        if p.baile > 0:
            self.notas(x, y - 150, 1.0)
        pygame.draw.ellipse(self.lienzo, (90, 85, 80), (x - 45, y - 10, 90, 20))
        if p.invulnerable > 0 and int(self.reloj * 16) % 2:      # parpadeo de invulnerabilidad
            return y - 230 - sube
        if p.ella.salto > 0 or p.combi > 0:
            nombre, espejo = figuras["salta"], False
        else:
            paso = int(self.reloj * 8) % 2
            nombre = figuras["corre"][paso]
            espejo = paso == 1 and figuras["corre"][0] == figuras["corre"][1]
        # Squash & stretch: estirar al despegar, aplastar al caer
        ancho = alto = 1.0
        if p.ella.salto > c.DURA_SALTO - 0.12:
            ancho, alto = 0.88, 1.14
        elif p.combi <= 0 and p.ella.salto == 0 and p.ella.descanso > c.ATERRIZAJE - 0.1 > 0:
            ancho, alto = 1.15, 0.86
        if p.ella.salto == 0 and p.combi <= 0:      # rebote de cada paso
            sube += 7 * abs(math.sin(self.reloj * math.pi * 8 / 2))
        img = self.img.get(nombre, 230, espejo)
        if (ancho, alto) != (1.0, 1.0):
            img = pygame.transform.smoothscale(img, (int(img.get_width() * ancho), int(img.get_height() * alto)))
        rect = img.get_rect(midbottom=(x, y - sube + 8))
        if p.invulnerable > c.INVULNERABLE - 0.1:      # cuadro de impacto: silueta blanca
            img = img.copy()
            img.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
        self.lienzo.blit(img, rect)
        if p.escudo:
            giro = int(self.reloj * 8) % 8                  # ocho tramos; se apagan dos, en pasos
            for i in range(8):
                if (i - giro) % 8 < 2:
                    continue
                a0, a1 = i * math.pi / 4, (i + 0.7) * math.pi / 4
                puntos = [(x + 140 * math.cos(a), rect.centery + 140 * math.sin(a)) for a in (a0, (a0 + a1) / 2, a1)]
                pygame.draw.lines(self.lienzo, c.NEGRO, False, puntos, 11)
                pygame.draw.lines(self.lienzo, c.AZUL, False, puntos, 6)
        return rect.top

    def entrar(self, p, x, y):
        """Corre hacia la puerta: mas chica y mas arriba hasta cruzarla."""
        k = suave((c.DURA_ENTRADA - p.entrada - 0.6) / (c.DURA_ENTRADA - 0.6))
        _, y_puerta, _ = proyectar(0, self.z_torre(p))
        pies = y + (y_puerta + 5 - y) * k
        paso = int(self.reloj * 8) % 2
        figuras = self.quien()
        nombre = figuras["corre"][paso]
        espejo = paso == 1 and figuras["corre"][0] == figuras["corre"][1]
        return self.sprite(nombre, x, pies, 230 * (1 - 0.55 * k), espejo)

    def dibujar_tigre(self, p):
        """Alan corre adelante, en perspectiva; crece con cada voz que lo repite."""
        x, pies, e = proyectar(p.tigre.x, p.z_tigre())
        alto = (320 + 60 * p.voces) * e
        sube = math.sin(math.pi * (1 - p.tigre.salto / c.DURA_SALTO)) * 110 * e if p.tigre.salto > 0 else 0
        if p.galope > 0:                                        # a caballo, sea premio o poder
            sube += self.caballo(x, pies - sube, 1.25 * e)
        if p.baile_alan > 0:                                    # menea de lado a lado
            x += 28 * e * math.sin(self.reloj * 9)
            self.notas(x, pies - alto * 0.6, 1.5 * e)
        pygame.draw.ellipse(self.lienzo, (90, 85, 80), (x - 50 * e, pies - 10 * e, 100 * e, 20 * e))
        if p.mareo > 0:
            x += 10 * math.sin(self.reloj * 22)
        if p.levanta_pierna or p.pateando > 0:                  # patadita o cono pateado: aviso y golpe
            nombre, alto = "alan_patea", alto * 1.2
            sube = 150 * e                                      # brinca: la suela se ve por encima de ti
            if p.levanta_pierna:                                # tiembla mientras carga la pierna
                x += (-3, 3)[int(self.reloj * 24) % 2]
        elif p.golpe_visible > 0 or p.carga > 0:
            nombre, alto = "alan_lanza", alto * 1.05
        elif p.tigre.salto > 0 or p.galope > 0:
            nombre = "alan_salta"
        elif p.baile_alan > 0:
            nombre = ("alan_grita", "alan_corre")[int(self.reloj * 5) % 2]
        else:
            nombre = ("alan_corre", "alan_corre2")[int(self.reloj * 8) % 2]
        arriba = self.sprite(nombre, x, pies - sube, alto)
        self.pegar_cara(nombre, "cara_alan", 1.2 + 0.15 * p.voces, 6 * math.sin(self.reloj * 9))
        if p.mareo > 0:                                         # estrellitas
            for i in range(4):
                a = self.reloj * 7 + i * math.pi / 2
                pygame.draw.circle(self.lienzo, c.AMARILLO, (x + 60 * math.cos(a), arriba + 10 + 15 * math.sin(a)), 9)
        if p.levanta_pierna:
            if "patadita" in self.vistos:           # ya la conoce: solo las flechas
                self.flecha("izq", x - 90, arriba + 60, c.ROJO)
                self.flecha("der", x + 90, arriba + 60, c.ROJO)
            else:
                self.etiqueta("¡PATADITA! Cámbiate", x, arriba - 30, c.ROJO)
            return
        if p.galope > 0:
            self.etiqueta("A CABALLO", x, arriba - 30, c.NARANJA)
        if p.t > 6 or self.hay_titular(p):     # "¿ALAN?" solo al inicio: despues la cara basta
            return
        self.etiqueta("¿ALAN?", x, arriba - 30, c.NARANJA)
        # Parece Alan, pero nadie lo ha confirmado
        sube = 6 * math.sin(self.reloj * 5)
        if arriba - 85 > 200:
            self.texto("?", x, arriba - 85 + sube, 96, c.AMARILLO)
        else:                                   # muy grande: va al costado para no chocar con el marcador
            self.texto("?", x + 125, arriba - 30 + sube, 96, c.AMARILLO)
        if p.mareo > 2:
            self.texto("¿?", x + 70, arriba + 10, 48, c.AZUL)

    def hay_titular(self, p):
        """Hay un texto grande arriba al centro: lo demas se aparta."""
        return (p.carga > 0 or p.aviso_foto > 0 or p.aviso_premio > 0 or self.grito is not None
                or self.reloj < self.mensaje_hasta)

    def tanques(self, p):
        """Mientras Alan carga, el tanque rueda de el hacia ti por el carril naranja."""
        if p.carga <= 0:
            return
        total = c.CARGA_RUGIDO if p.rugiendo else c.CARGA
        avance = 1 - p.carga / total
        z = p.z_tigre() * (1 - avance)
        for k in ((-1, 0, 1) if p.rugiendo else (p.objetivo,)):
            x, y, e = proyectar(k, z)
            img = self.img.get("tanque", int(180 * e)).copy()
            img.fill((50, 50, 55), special_flags=pygame.BLEND_RGB_ADD)    # el sprite es casi negro: lo aclaro
            bote = abs(math.sin(avance * math.pi * 3))                    # tres botes hasta llegar
            if bote < 0.2:                      # al tocar el suelo se aplasta
                img = pygame.transform.smoothscale(img, (int(img.get_width() * 1.15), int(img.get_height() * 0.85)))
            rect = img.get_rect(midbottom=(x, y + 10 * e - 70 * e * bote))
            borde = [(rect.x + a, rect.y + b) for a, b in pygame.mask.from_surface(img).outline(3)]
            if len(borde) > 2:                  # borde blanco para que el tanque negro se vea sobre la via
                pygame.draw.lines(self.lienzo, c.BLANCO, True, borde, 3)
            self.lienzo.blit(img, rect)
            primero = "zarpazo" not in self.vistos and "fallo" not in self.vistos
            if primero and not p.rugiendo and avance > 0.3:     # solo el primero, ya separado de Alan
                self.etiqueta("¡TANQUE!", x, rect.top - 22, c.NARANJA)

    def carril_en_peligro(self, p):
        """Pinta de naranja el carril por donde viene el tanque o el cono que patea Alan."""
        for cono in (x for x in p.cosas if x.tipo == "pateado" and x.z > 0):
            capa = pygame.Surface((c.ANCHO, c.ALTO), pygame.SRCALPHA)
            puntos = [proyectar(cono.carril + a, z)[:2] for a, z in ((-0.5, cono.z), (0.5, cono.z), (0.5, -2), (-0.5, -2))]
            pygame.draw.polygon(capa, (*c.NARANJA, 150), puntos)
            self.lienzo.blit(capa, (0, 0))
        if p.carga <= 0 and p.golpe_visible <= 0:
            return
        capa = pygame.Surface((c.ANCHO, c.ALTO), pygame.SRCALPHA)
        for k in ((-1, 0, 1) if p.rugiendo else (p.objetivo,)):
            lejos = p.z_tigre()
            puntos = [proyectar(k + a, z)[:2] for a, z in ((-0.5, lejos), (0.5, lejos), (0.5, -2), (-0.5, -2))]
            pygame.draw.polygon(capa, (*c.NARANJA, 200 if p.golpe_visible > 0 else 150), puntos)
        self.lienzo.blit(capa, (0, 0))
        if p.rugiendo and p.carga > 0:
            self.texto("¡TANQUES! ¡SALTA!", c.ANCHO / 2, 135, 64, c.NARANJA)

    def carrera(self, p, dt):
        self.reloj += dt
        if p.estado in ("intro", "carrera", "entrando"):
            self.avance += dt * p.velocidad()
        fuerza = min(1.0, max(0.0, (p.t - 4) / 15))
        fuerza *= 1 - suave((p.progreso() - 0.78) / 0.1)       # al final el camino se endereza
        camino["curva"] = 0.1 * fuerza * math.sin(self.avance / 330)
        camino["subida"] = 0.03 * fuerza * math.sin(self.avance / 210)
        self.escenario(p)
        self.carril_en_peligro(p)
        detras = [x for x in p.cosas if x.z <= 0]
        zt = p.z_tigre()
        adelante = sorted((x for x in p.cosas if x.z > 0), key=lambda x: -x.z)
        for cosa in (x for x in adelante if x.z > zt):
            self.cosa(cosa)
        if p.estado != "entrando":
            self.dibujar_tigre(p)
        for cosa in (x for x in adelante if x.z <= zt):
            self.cosa(cosa)
        self.tanques(p)
        self.llantas(p, proyectar)
        x, y, _ = proyectar(p.ella.x, 0)
        self.pos_ella = (x, y - 110)
        if p.estado == "entrando":
            arriba = self.entrar(p, x, y)
        else:
            arriba = self.ella(p, x, y)
        for cosa in detras:
            self.cosa(cosa)
        if p.estado == "entrando":
            self.texto("¡BAYÓVAR!", c.ANCHO / 2, 160, 96, c.AMARILLO)
            negro = suave((0.45 - p.entrada) / 0.45)          # fundido a negro al cruzar la puerta
            if negro > 0:
                self.velo((0, 0, 0), int(255 * negro))
            return
        if self.hay_que_saltar(p):                              # el cono queda tapado por tu personaje
            self.etiqueta("¡SALTA!", x, arriba - 15, c.NARANJA)
        elif p.t < 6 or p.dos_jugadores:       # al inicio, para que sepas cual eres
            self.etiqueta("J1 TÚ" if p.dos_jugadores else "TÚ", x, arriba - 15, c.AZUL)
        self.lluvia_billetes(p)
        self.marcador_poderes(p)
        self.onda_gaaa(p, x, arriba)
        self.lineas_de_velocidad(p)
        self.mover_particulas(dt)
        self.mover_ondas()
        self.gritando(p)
        self.marcador(p)
        if p.aviso_premio > 0 and self.reloj >= self.mensaje_hasta:     # un texto arriba a la vez
            self.aviso_premio(p)
        if p.estado == "intro":
            self.texto("¡ALCANZA A ALAN!", c.ANCHO / 2, 250, 96, c.AMARILLO)
        if p.t < 9 and p.estado == "carrera":
            self.controles(c.ANCHO - 16, 100)
        if 0.9 < p.progreso() < 0.97 and p.estado == "carrera":
            self.texto("¡YA CASI! ¡BAYÓVAR!", c.ANCHO / 2, 160, 64, c.AMARILLO)
        if p.aviso_foto > 0 and p.estado == "carrera":
            if p.aviso_foto > 0.8:
                self.velo((255, 255, 255), int(255 * (p.aviso_foto - 0.8) / 0.1))
            self.texto("¡Muy lejos! Salió borrosa.", c.ANCHO / 2, 135, 48, c.AMARILLO)
            self.texto("Alcánzalo en Bayóvar", c.ANCHO / 2, 180, 36)
        if self.reloj < self.mensaje_hasta:          # el letrero baja con easing
            entra = suave((self.reloj - (self.mensaje_hasta - 1.4)) / 0.25)
            self.texto(self.mensaje, c.ANCHO / 2, 150 + 50 * entra, 64, self.color_mensaje)
        if self.ver_cajas:
            self.cajas(p)

    def cajas(self, p):
        """F1: las mismas cajas que usan las reglas, dibujadas en 3D sobre la pista."""
        zt = p.z_tigre()
        visibles = [(p.ella.caja(0), c.VERDE), (p.tigre.caja(zt), c.NARANJA)]
        for cosa in p.cosas:
            if cosa.z < 70:
                color = c.AMARILLO if cosa.tipo == "tren" else (c.ROJO if cosa.tipo in c.OBSTACULOS else c.AZUL)
                visibles.append((cosa.caja(), color))
        if p.carga > 0:                         # el tanque mientras rueda hacia ti
            total = c.CARGA_RUGIDO if p.rugiendo else c.CARGA
            visibles += [(t, c.NARANJA) for t in p.cajas_tanque(zt * p.carga / total)]
        for caja, color in visibles:
            self.caja_3d(caja, color)
        self.etiqueta_simple("F1: cajas de colisión", 150, 110, (20, 18, 30), 22)

    def caja_3d(self, caja, color):
        """Proyecta las 8 esquinas de la caja y une las que difieren en un solo eje."""
        z0, z1 = max(caja.z - caja.fondo / 2, -2.0), caja.z + caja.fondo / 2
        if z1 <= -2.0:
            return
        esquinas = {}
        for i, x in enumerate((caja.x - caja.ancho / 2, caja.x + caja.ancho / 2)):
            for j, z in enumerate((z0, z1)):
                px, py, e = proyectar(x, z)
                for k, y in enumerate((caja.y, caja.y + caja.alto)):
                    esquinas[i, j, k] = (px, py - y * PIXELES_POR_PISO * e)
        for a in esquinas:
            for b in esquinas:
                if a < b and sum(u != v for u, v in zip(a, b)) == 1:
                    pygame.draw.line(self.lienzo, color, esquinas[a], esquinas[b], 2)

    def ultima_vida(self):
        """Te queda una vida: el borde de la pantalla late en rojo, en dos pasos (sin sonido)."""
        fuerte = int(self.reloj * 3) % 2 == 0
        capa = pygame.Surface((c.ANCHO, c.ALTO), pygame.SRCALPHA)
        for grueso, alfa in ((36, 60 if fuerte else 25), (14, 170 if fuerte else 80)):
            pygame.draw.rect(capa, (*c.ROJO, alfa), capa.get_rect(), grueso)
        self.lienzo.blit(capa, (0, 0))

    def marcador(self, p):
        peligro = p.vidas == 1 and p.estado == "carrera"
        if peligro:
            self.ultima_vida()
        self.panel(pygame.Rect(16, 14, 360, 70))
        self.texto("J1", 50, 49, 36, c.AZUL)
        for i in range(c.VIDAS):
            color = c.ROJO if p.vidas > i else c.VACIO
            if peligro and i == 0 and int(self.reloj * 6) % 2:      # el ultimo corazon parpadea
                color = c.BLANCO
            self.corazon(105 + i * 55, 47, 0.95, color)
        # Barra de progreso hacia la torre
        barra = pygame.Rect(c.ANCHO / 2 - 230, 32, 460, 26)
        self.panel(barra.inflate(24, 44))
        pygame.draw.rect(self.lienzo, c.VACIO, barra, border_radius=4)
        lleno = barra.copy()
        lleno.width = max(26, int(barra.width * p.progreso()))
        pygame.draw.rect(self.lienzo, c.VERDE, lleno, border_radius=4)
        self.texto("BAYÓVAR", barra.right - 20, barra.bottom + 16, 22)
        for i, g in enumerate(c.GRITOS):               # marcas de los gritos
            gx = barra.x + barra.width * g
            gritó = p.voces > i or p.progreso() >= g
            pygame.draw.circle(self.lienzo, c.NARANJA if gritó else (120, 110, 120), (gx, barra.centery), 11)
            self.texto("!", gx, barra.centery + 1, 22, c.BLANCO, borde=False)
        if p.escudo:
            self.icono("escudo", 345, 49, 0.7)
        pygame.draw.circle(self.lienzo, c.AZUL, (lleno.right - 13, barra.centery), 15)
        pygame.draw.circle(self.lienzo, c.BLANCO, (lleno.right - 13, barra.centery), 15, 3)
        # Estado de Alan
        self.panel(pygame.Rect(c.ANCHO - 316, 14, 300, 70))
        if p.baile_alan > 0:
            estado, color = "¡BAILANDO!", c.AZUL
        elif p.galope > 0:
            estado, color = "¡A CABALLO!", c.NARANJA
        elif p.mareo > c.MAREO:
            estado, color = "¡CONFUNDIDO!", c.AZUL
        elif p.mareo > 0:
            estado, color = "¡MAREADO!", c.AMARILLO
        else:
            estado, color = "", c.NARANJA
        # Cara de Alan y su barra: llena = esta por tirarte un tanque
        cara = self.img.get("cara_alan", 52)
        self.lienzo.blit(cara, cara.get_rect(center=(c.ANCHO - 280, 49)))
        fraccion = 1.0 if p.puede_atacar() else 1 - p.recarga / max(p.recarga, p.recarga_total, 0.01)
        barra = pygame.Rect(c.ANCHO - 240, 60 if estado else 40, 210, 18)
        pygame.draw.rect(self.lienzo, c.VACIO, barra, border_radius=3)
        lleno = barra.copy()
        lleno.width = int(barra.width * fraccion)
        destello = p.puede_atacar() and int(self.reloj * 6) % 2   # llena: parpadea
        pygame.draw.rect(self.lienzo, c.AMARILLO if destello else c.NARANJA, lleno, border_radius=3)
        pygame.draw.rect(self.lienzo, c.NEGRO, barra, 2, border_radius=3)
        if estado:
            self.texto(estado, barra.centerx, 33, 28, color)

    def aviso_premio(self, p):
        """Lo que hace el potenciador recien agarrado, en una frase arriba."""
        color, frase = AVISOS[p.ultimo_premio]
        caja = pygame.Rect(0, 0, 820, 56)
        caja.center = (c.ANCHO / 2, 128)
        self.caja(caja, color)
        self.texto(frase, c.ANCHO / 2, 129, 28)

    def gritando(self, p):
        """Persona que entra por un costado y grita durante la carrera."""
        if not self.grito:
            return
        quien, desde = self.grito
        t = self.reloj - desde
        if t > 2.2:
            self.grito = None
            return
        lado = 1 if quien in ("cobrador", "castillo") else -1
        entra = suave(t / 0.3) - suave((t - 1.8) / 0.4)
        x = c.ANCHO / 2 + lado * (c.ANCHO / 2 + 150 - 330 * entra)
        arriba = self.sprite(quien, x, c.ALTO - 40, 330)
        if quien == "castillo":
            self.pegar_cara("castillo", "cara_castillo")
            frase = "¡Ahí te va mi lápiz!"
            for i, k in enumerate((1, 0, -1)):  # los lapices salen de su mano uno tras otro, a cada carril
                vuelo = (t - 0.1 - 0.15 * i) / (c.CASTILLO_LANZA - 0.4)
                if 0 < vuelo < 1:
                    lx, ly, le = proyectar(k, c.Z_LAPIZ)
                    px = x - 60 + (lx - x + 60) * vuelo
                    py = arriba + 60 + (ly - arriba - 60) * vuelo - 160 * math.sin(math.pi * vuelo)
                    self.lapiz(px, py, 0.9 - 0.5 * vuelo)
        else:
            frase = ("¡Mi grupo de WhatsApp lo confirma!", "¡Bayóvar, Bayóvar! ¡Va adelante!", "¡Yo lo vi! Bueno, mi primo.")[min(2, p.gritos - 1)]
        globo = pygame.Rect(0, 0, self.fuentes[28].size(frase)[0] + 40, 70)
        globo.midbottom = (x - lado * 60, arriba + 10)
        globo.clamp_ip(self.lienzo.get_rect())
        pygame.draw.rect(self.lienzo, c.BLANCO, globo, border_radius=4)
        pygame.draw.rect(self.lienzo, c.NEGRO, globo, 4, border_radius=4)
        self.texto(frase, globo.centerx, globo.centery, 28, c.NEGRO, borde=False)
        if quien == "castillo":
            self.texto("¡LÁPICES! ¡SALTA!", c.ANCHO / 2, 135, 48, c.NARANJA)
        elif t < 1.4:
            self.texto(f"¡MÁS GENTE LE CREE! {p.voces}/3", c.ANCHO / 2, 135, 48, c.NARANJA)

    def chispas(self, x, y, color, n=18, fuerza=420, tam=8, gravedad=900):
        for _ in range(n):
            a = random.uniform(0, 2 * math.pi)
            v = random.uniform(0.3, 1) * fuerza
            self.particulas.append(Particula(x, y, math.cos(a) * v, math.sin(a) * v - fuerza * 0.4,
                                             random.uniform(0.4, 0.8), color, tam * random.uniform(0.6, 1.3), gravedad))

    def confeti(self, n=6):
        colores = (c.AZUL, c.VERDE, c.AMARILLO, c.BLANCO)       # sin el naranja: es de Alan
        for _ in range(n):
            self.particulas.append(Particula(random.uniform(0, c.ANCHO), -20, random.uniform(-60, 60),
                                             random.uniform(100, 260), 4.0, random.choice(colores), 9, 40))

    def onda(self, x, y, color):
        """Anillo que crece desde ti al agarrar un potenciador, con un destello corto."""
        self.ondas.append((x, y, color, self.reloj))
        self.destello = 2 / c.FPS

    def mover_ondas(self):
        for onda in list(self.ondas):
            x, y, color, desde = onda
            k = (self.reloj - desde) / 0.25
            if k >= 1:
                self.ondas.remove(onda)
                continue
            pygame.draw.circle(self.lienzo, color, (x, y), 20 + 140 * k, 6)
        if self.destello > 0:
            self.destello -= 1 / c.FPS
            self.velo(c.BLANCO, 50)

    def lineas_de_velocidad(self, p):
        """Con turbo: trazos blancos en los bordes que apuntan al punto de fuga."""
        if p.turbo <= 0:
            return
        azar = random.Random(int(self.reloj * 20))          # cambian 20 veces por segundo
        for _ in range(10):
            a = azar.uniform(0, 2 * math.pi)
            r0 = azar.uniform(430, 520)
            largo = azar.uniform(40, 90)
            ux, uy = math.cos(a), math.sin(a)
            pygame.draw.line(self.lienzo, c.BLANCO, (640 + ux * r0, 360 + uy * r0), (640 + ux * (r0 + largo), 360 + uy * (r0 + largo)), 3)

    def mover_particulas(self, dt):
        for q in list(self.particulas):
            q.vida -= dt
            if q.vida <= 0:
                self.particulas.remove(q)
                continue
            q.vy += q.gravedad * dt
            q.x, q.y = q.x + q.vx * dt, q.y + q.vy * dt
            tam = q.tam * (0.4 + 0.6 * q.vida / q.total)
            pygame.draw.rect(self.lienzo, q.color, (q.x - tam / 2, q.y - tam / 2, tam, tam))

    def titulo(self, dos, record):
        self.reloj += 1 / c.FPS
        self.poner_fondo(self.fondo)
        self.texto("ALAN GARCÍA", c.ANCHO / 2, 95, 96, c.AMARILLO)
        self.texto("ESTÁ VIVO", c.ANCHO / 2, 195, 96, c.AMARILLO)
        caja = pygame.Rect(0, 0, 360, 84)
        caja.center = (c.ANCHO / 2, 600)
        self.caja(caja, c.AZUL, c.NEGRO, 5)
        self.texto("JUGAR", c.ANCHO / 2, 603, 48, c.BLANCO, borde=False)
        if int(self.reloj * 2) % 2:
            self.texto("CLIC o ESPACIO: empezar", c.ANCHO / 2, 680, 28)
        if record:
            self.texto(f"Mejor tiempo: {record:.1f} s", c.ANCHO - 160, 30, 22)

    def elegir(self):
        self.poner_fondo(self.fondo)
        self.texto("¿CON QUIÉN CORRES?", c.ANCHO / 2, 90, 64)
        for i, (quien, figura) in enumerate((("chica", "chica_frente"), ("chico", "chico_frente"))):
            x, marcado = c.ANCHO / 2 + (-230, 230)[i], self.personaje == quien
            caja = pygame.Rect(0, 0, 330, 440)
            caja.center = (x, 400)
            self.panel(caja, c.AZUL if marcado else (20, 18, 30), 230 if marcado else 150, 26)
            pygame.draw.rect(self.lienzo, c.BLANCO, caja, 5 if marcado else 2, border_radius=4)
            self.sprite(figura, x, 540, 330)
            self.texto(quien.upper(), x, 580, 48)
        self.texto("CLIC en uno, o FLECHAS y ESPACIO", c.ANCHO / 2, 680, 28)

    def historia(self, n_escena, n_linea, letras, dos):
        self.reloj += 1 / c.FPS
        escena = ESCENAS[n_escena]
        self.poner_fondo(self.fondo)
        if escena["fondo"] == "tv":
            self.tele()
        elif escena["fondo"] == "fotos":
            self.fotos(n_linea)
        if escena["sombra"]:
            latido = 1 + 0.03 * math.sin(self.reloj * 3)
            self.sprite("sombra", 640, 560, escena["sombra"] * latido, alfa=170)
        quien_habla = escena["lineas"][n_linea][0]
        if escena["personajes"] and escena["fondo"] not in ("tv", "fotos"):     # una vereda para que no floten
            pygame.draw.rect(self.lienzo, (175, 170, 160), (0, 520, c.ANCHO, 60))
            pygame.draw.rect(self.lienzo, (120, 115, 108), (0, 520, c.ANCHO, 8))
        for nombre, x, alto in escena["personajes"]:
            figura = self.quien()["frente"] if nombre == "TU" else nombre
            pygame.draw.ellipse(self.lienzo, (60, 55, 50), (x - alto * 0.22, 548, alto * 0.44, 18))     # sombra en el suelo
            salto = 10 * abs(math.sin(self.reloj * 10)) if nombre == quien_habla else 0
            self.sprite(figura, x, 560 - salto, alto)
            if nombre == "bayly":
                self.pegar_cara("bayly", "cara_bayly")
            elif nombre == "alan_grita":
                self.pegar_cara("alan_grita", "cara_alan")
        if escena.get("controles"):
            self.controles(c.ANCHO - 20, 60)
            if dos:
                for i, t in enumerate("ADWQSE"):
                    self.tecla(t, 760 + i * 66, 200, c.NARANJA)
        caja = pygame.Rect(40, 560, c.ANCHO - 80, 145)
        self.caja(caja, (250, 248, 240), c.NEGRO, 5)
        texto = escena["lineas"][n_linea][1]
        if texto.startswith("Jugador 2") and not dos:
            texto = "A Alan lo maneja la computadora. ¡Alcánzalo antes de Bayóvar!"
        if quien_habla in NOMBRES:
            nombre = NOMBRES[quien_habla]
            ancho = self.fuentes[28].size(nombre)[0] + 34
            etiqueta = pygame.Rect(70, 538, ancho, 44)
            pygame.draw.rect(self.lienzo, COLOR_NOMBRE[quien_habla], etiqueta, border_radius=4)
            self.texto(nombre, etiqueta.centerx, etiqueta.centery + 1, 28, c.BLANCO, borde=False)
        self.parrafo(texto[:letras], 80, 598, c.ANCHO - 230, 36, c.NEGRO)
        if letras >= len(texto) and int(self.reloj * 3) % 2:
            self.texto("ESPACIO >>", c.ANCHO - 150, 680, 28, c.NEGRO, borde=False)
        self.texto("ENTER: saltar historia", c.ANCHO - 140, 24, 22)

    def tele(self):
        """Marco de noticiero: oscurece el fondo y pone el cintillo EN VIVO."""
        self.velo((15, 15, 35), 170)
        pygame.draw.rect(self.lienzo, (40, 40, 50), (20, 20, c.ANCHO - 40, 520), 14, border_radius=4)
        pygame.draw.rect(self.lienzo, c.ROJO, (60, 50, 170, 50), border_radius=4)
        self.texto("EN VIVO", 145, 76, 28, c.BLANCO, borde=False)
        pygame.draw.rect(self.lienzo, c.AMARILLO, (250, 50, c.ANCHO - 310, 50), border_radius=4)
        self.texto("ÚLTIMO MINUTO: ¿ALAN ESTÁ VIVO?", 250 + (c.ANCHO - 310) / 2, 76, 28, c.NEGRO, borde=False)

    def fotos(self, n_linea):
        """Tres polaroids con la cara de Alan mal pegada; el detector de caras las revisa."""
        self.velo((15, 15, 35), 150)
        for i, (cuerpo, pie) in enumerate(FOTOS):
            x, angulo = 260 + i * 380, (-6, 4, -3)[i]
            foto = pygame.Surface((300, 360), pygame.SRCALPHA)
            foto.fill((245, 242, 235))
            pygame.draw.rect(foto, (120, 130, 140), (20, 20, 260, 260))
            self.lienzo, lienzo = foto, self.lienzo         # dibujar el sprite dentro de la foto
            self.sprite(cuerpo, 150, 275, 240)
            self.pegar_cara(cuerpo, "cara_alan", 1.1, 8)
            self.texto(pie, 150, 312, 28, c.NEGRO, borde=False)
            self.texto("Foto: J. B.", 235, 345, 22, (110, 105, 100), borde=False)
            if n_linea == 0:                    # el detector escanea la foto de arriba abajo
                barrido = 20 + (self.reloj * 220 + i * 90) % 260
                pygame.draw.line(foto, c.VERDE, (20, barrido), (280, barrido), 4)
            else:                               # y encuentra la misma cara en las tres
                caja = self.caja_cara.inflate(16, 16)
                pygame.draw.rect(foto, c.VERDE, caja, 4)
                etiqueta = pygame.Rect(caja.x - 2, caja.bottom, 150, 26)
                pygame.draw.rect(foto, c.VERDE, etiqueta)
                self.texto(f"ALAN {(97, 94, 99)[i]} %", etiqueta.centerx, etiqueta.centery, 22, c.BLANCO, borde=False)
            self.lienzo = lienzo
            foto = pygame.transform.rotozoom(foto, angulo, 1.0)
            self.lienzo.blit(foto, foto.get_rect(center=(x, 300)))

    RETRACTA = ("Lo leí en un grupo de WhatsApp...", "Yo solo gritaba mi ruta...", "Yo grité porque ellos gritaban...")
    GRITAN = ("¡LO VIERON!", "¡ESTÁ VIVO!", "¡VA ADELANTE!")

    def globo(self, texto, x, y, tachado=False, tam=28):
        ancho = self.fuentes[tam].size(texto)[0] + 34
        caja = pygame.Rect(0, 0, ancho, tam + 30)
        caja.midbottom = (max(ancho / 2 + 8, min(c.ANCHO - ancho / 2 - 8, x)), y)
        pygame.draw.polygon(self.lienzo, c.NEGRO, [(x - 13, caja.bottom - 2), (x + 13, caja.bottom - 2), (x, caja.bottom + 20)])
        self.caja(caja, c.BLANCO)
        pygame.draw.polygon(self.lienzo, c.BLANCO, [(x - 9, caja.bottom - 4), (x + 9, caja.bottom - 4), (x, caja.bottom + 13)])
        self.texto(texto, caja.centerx, caja.centery, tam, c.NEGRO, borde=False)
        if tachado:
            pygame.draw.line(self.lienzo, c.ROJO, (caja.left + 10, caja.centery), (caja.right - 10, caja.centery), 6)

    def escenario_torre(self):
        self.poner_fondo(self.fondo)
        self.sprite("estacion", 640, 560, 470)
        self.cartel()
        suelo = pygame.Surface((c.ANCHO, 190), pygame.SRCALPHA)
        suelo.fill((*CONCRETO, 240))
        self.lienzo.blit(suelo, (0, c.ALTO - 190))
        pygame.draw.rect(self.lienzo, c.AMARILLO, (0, c.ALTO - 190, c.ANCHO, 14))     # linea amarilla del anden
        for i in range(9):
            pygame.draw.line(self.lienzo, BORDE, (i * 160, c.ALTO - 176), (i * 160 - 60, c.ALTO), 3)

    def tamano_tigre(self, miradas):
        return (500, 360, 240, 150)[min(3, miradas)]

    def torre_escena(self, p, dt):
        self.reloj += dt
        self.escenario_torre()
        desmentidos = p.gritos - p.voces + p.miradas      # los que ya se desdijeron
        for i, quien in enumerate(GRITONES):
            x = 85 + i * 140
            retracto = i < desmentidos
            alto = 115 if retracto else 145
            self.sprite(quien, x, 410, alto)
            self.globo(self.GRITAN[i], x, 410 - alto - 4 - 44 * (i % 2), tachado=retracto, tam=22)   # alturas alternadas para no taparse
        # Alan se achica con cada foto y la cara se le despega
        avance = min(3, 3 - p.miradas_necesarias() + p.miradas)   # 0 = completo, 3 = la foto casi se cae
        alto = self.tamano_tigre(avance)
        temblor = 0
        if p.aviso > 0:
            alto *= 1.06
            temblor = (-4, 4)[int(self.reloj * 20) % 2]
        if p.rugido > 0:
            alto *= 1.15
            temblor = 8 * math.sin(self.reloj * 60)
        self.sprite("alan_grita", 930 + temblor, 705, alto, alfa=(255, 225, 190, 150)[avance])
        # Cada mirada despega un poco mas la foto pegada
        self.pegar_cara("alan_grita", "cara_alan", 1.0, (0, 14, 32, 60)[avance], 12 * avance, 10 * avance)
        if p.rugido > 0:
            self.texto("¡DEMUÉSTRENLO!", 930, 705 - alto - 20, 64, c.NARANJA)
        # De espaldas hasta la primera mirada
        figuras = self.quien()
        sacude = 6 * math.sin(self.reloj * 50) if p.bloqueo > c.BLOQUEO_MIRADA - 0.3 else 0
        nombre = figuras["frente"] if p.miradas > 0 or p.bloqueo > 0 else figuras["corre"][0]
        arriba = self.sprite(nombre, 540 + sacude, 700, 360)
        self.mover_particulas(dt)
        if p.estado == "torre" and p.miradas and p.t_torre - p.t_mirada < 1.8:
            self.globo("«" + self.RETRACTA[min(2, desmentidos - 1)] + "»", c.ANCHO / 2 + 120, 690, tam=36)
        self.marcador_torre(p, arriba)
        if p.estado == "torre" and p.miradas and p.t_torre - p.t_mirada < 0.15:      # flash de la foto, encima de todo
            self.velo((255, 255, 255), int(255 * (1 - (p.t_torre - p.t_mirada) / 0.15)))
        if p.estado == "duda":
            self.velo((10, 10, 20), 90)
            if p.duda > c.DURA_DUDA - 0.4:                # fundido desde negro
                self.velo((0, 0, 0), int(255 * (p.duda - (c.DURA_DUDA - 0.4)) / 0.4))
            caja = pygame.Rect(40, 575, c.ANCHO - 80, 120)
            pygame.draw.rect(self.lienzo, (250, 248, 240), caja, border_radius=4)
            pygame.draw.rect(self.lienzo, c.NEGRO, caja, 5, border_radius=4)
            etiqueta = pygame.Rect(70, 553, 80, 44)
            pygame.draw.rect(self.lienzo, c.AZUL, etiqueta, border_radius=4)
            self.texto("TÚ", etiqueta.centerx, etiqueta.centery + 1, 28, c.BLANCO, borde=False)
            self.globo("¡DEMUÉSTRENLO, PUES, IMBÉCILES!", 900, 200, tam=36)
            linea = "¡Te alcancé, Alan!" if p.duda > 1.6 else "Con gusto. Una foto por chismoso."
            self.parrafo(linea, 80, 615, c.ANCHO - 200, 36, c.NEGRO)
            self.texto("¡LLEGASTE A BAYÓVAR!", c.ANCHO / 2, 70, 64, c.AMARILLO)

    def marcador_torre(self, p, arriba):
        if p.estado != "torre":
            return
        n = p.miradas_necesarias()
        self.texto(f"TÓMALE {n} {'FOTO' if n == 1 else 'FOTOS'}", c.ANCHO / 2, 36, 36, c.AMARILLO)
        for i in range(n):
            x = c.ANCHO / 2 + (i - (n - 1) / 2) * 90
            lleno = p.miradas > i
            pygame.draw.ellipse(self.lienzo, c.BLANCO if lleno else c.VACIO, (x - 34, 66, 68, 40))
            pygame.draw.ellipse(self.lienzo, c.NEGRO, (x - 34, 66, 68, 40), 4)
            if lleno:
                pygame.draw.circle(self.lienzo, c.AZUL, (x, 86), 13)
        # Tiempo restante
        resto = max(0.0, 1 - p.t_torre / c.TIEMPO_TORRE)
        pygame.draw.rect(self.lienzo, c.VACIO, (c.ANCHO / 2 - 140, 118, 280, 10), border_radius=4)
        pygame.draw.rect(self.lienzo, c.ROJO if resto < 0.35 else c.BLANCO, (c.ANCHO / 2 - 140, 118, 280 * resto, 10), border_radius=4)
        bx, by = 230, 620                       # el boton va abajo a la izquierda, sin tapar el cartel
        if p.rugido > 0:
            self.texto("¡ESPERA! Saldría movida", bx + 60, by, 48, c.ROJO)
        elif p.bloqueo <= 0:
            latido = 1 + 0.08 * math.sin(self.reloj * 10)
            caja = pygame.Rect(0, 0, 230 * latido, 64 * latido)
            caja.center = (bx, by)
            pygame.draw.rect(self.lienzo, c.BLANCO, caja.inflate(8, 8), border_radius=4)
            pygame.draw.rect(self.lienzo, c.AZUL, caja, border_radius=4)
            self.texto("ESPACIO", bx, by + 1, 36, c.BLANCO, borde=False)
            if p.miradas == 0:
                self.texto("¡AHORA SÍ: FOTO!", bx + 40, by - 70, 48, c.AMARILLO)
        if p.dos_jugadores:
            self.panel(pygame.Rect(c.ANCHO - 330, 150, 314, 80))
            self.texto("J2 [S] GRITA", c.ANCHO - 173, 175, 28, c.NARANJA)
            self.texto("la foto sale movida", c.ANCHO - 173, 208, 22)

    def victoria(self, p, t, record):
        """Ultima foto: la cara de Alan se cae y debajo estaba Jaime Bayly."""
        self.reloj += 1 / c.FPS
        self.escenario_torre()
        figuras = self.quien()
        self.sprite(figuras["frente"], 380, 700, 360)
        if t < 0.6:                                     # la foto de Alan se despega y cae
            self.sprite("alan_grita", 700, 705, 330)
            self.pegar_cara("alan_grita", "cara_alan", 1.0, 400 * t, 40 * t, 600 * t * t)
        else:
            if t < 0.62:
                self.chispas(700, 450, c.AMARILLO, 50, 600, 12)
            self.sprite("bayly", 700, 705, 330)
            self.pegar_cara("bayly", "cara_bayly")
            caida = min(1.0, (t - 0.6) / 0.4)
            cara = self.img.get("cara_alan", 70)
            cara = pygame.transform.rotate(cara, 160 + 40 * caida)
            self.lienzo.blit(cara, cara.get_rect(center=(760, 600 + 80 * caida)))
        if t < 0.3:                                     # fogonazo de la ultima foto
            self.velo((255, 255, 255), int(255 * (1 - t / 0.3)))
        if t > 0.9:
            self.confeti(4)
            entra = suave((t - 0.9) / 0.3)
            self.texto("¡ERA JAIME BAYLY!", c.ANCHO / 2, 40 + 50 * entra, 80, c.AMARILLO)
        if 1.2 < t < 2.6:
            self.globo("Tranquilo, compadre. La plata llega sola.", 700, 360, tam=28)
        self.mover_particulas(1 / c.FPS)
        frases = ("¿Y ahora qué reenvío?", "¡Bayóvar, Bayóvar! ¡Sube, hay sitio!", "¡Dicen que Bayly es Alan!")
        for i, quien in enumerate(GRITONES):
            desde = 2.6 + i * 0.9
            if t < desde:
                continue
            entra = suave((t - desde) / 0.35)
            x = 900 + i * 150 + (1 - entra) * 500
            self.sprite(quien, x, 705, 250)
            if t < 5.6 and (i == 2 or t < desde + 0.9):        # una frase a la vez
                self.globo(frases[i], x, 705 - 260, tam=28)
        if t > 5.6:
            self.panel(pygame.Rect(140, 145, c.ANCHO - 280, 250))
            self.texto("DEMOSTRADO, PUES.", c.ANCHO / 2, 183, 64, c.AMARILLO)
            self.texto("Tu detector: ALAN 99 %. La verdad: una cara pegada.", c.ANCHO / 2, 234, 36)
            if p.dos_jugadores:
                self.texto("GANA J1: lo demostró con fotos", c.ANCHO / 2, 280, 36, c.AZUL)
            else:
                self.texto(f"{p.t:.1f} s   |   mejor tiempo {record:.1f} s", c.ANCHO / 2, 280, 36)
            self.resultado(p, 335)
            self.texto("ENTER: otra vez", c.ANCHO / 2, 703, 28)
        elif p.dos_jugadores and 2.6 < t < 4.4:
            self.globo("J2: Mañana sale mi columna.", 700, 300, tam=28)

    def derrota(self, p, t):
        self.reloj += 1 / c.FPS
        if p.como_perdio == "vidas":                    # se escapo: Alan se pierde en el horizonte
            self.poner_fondo(self.fondo)
            if t < 1.6:
                k = suave(t / 1.6)
                nombre = ("alan_corre", "alan_corre2")[int(self.reloj * 8) % 2]
                self.sprite(nombre, 640, 700 - 280 * k, 330 * (1 - 0.8 * k))
                self.pegar_cara(nombre, "cara_alan", 1.2)
                self.texto("¡SE TE ESCAPÓ!", c.ANCHO / 2, 90, 80, c.ROJO)
            else:
                self.tele()
                self.sprite("bayly", 640, 555, 350)
                self.pegar_cara("bayly", "cara_bayly")
                self.globo("Ahora dicen que está en Suiza.", 640, 190, tam=36)
                self.texto(f"Te faltaba {round((1 - p.progreso()) * 100)}% para Bayóvar", c.ANCHO / 2, 578, 36)
        else:                                           # derrota por foto movida o por tiempo
            self.escenario_torre()
            self.sprite("sombra", 930, 720, 380 + 120 * suave(t / 1.0), alfa=210)
            self.pegar_cara("sombra", "cara_alan")
            self.sprite(self.quien()["frente"], 420, 700, 340)
            if p.como_perdio == "sustos":
                self.texto("Tu foto movida: 38 000 compartidos", c.ANCHO / 2, 70, 48, c.ROJO)
            else:
                self.texto("Cerró la estación. El chisme sigue abierto.", c.ANCHO / 2, 70, 48, c.ROJO)
            if t > 1.4:
                self.texto("Ahora tú eres la cuarta voz.", c.ANCHO / 2, 140, 48, c.AMARILLO)
        if p.dos_jugadores and t > 1.9:
            self.texto("GANA J2: Alan", c.ANCHO / 2, 290 if p.como_perdio != "vidas" else 618, 36, c.NARANJA)
        if t > 1.9:
            self.resultado(p, 640 if p.como_perdio != "vidas" else 655)
        if t > 1:
            self.texto("ENTER: otra vez", c.ANCHO / 2, 703, 28)

    def resultado(self, p, y):
        """El camino en 10 cuadros: rojo = hubo golpe, verde = recorrido limpio."""
        llego = p.progreso()
        for i, golpes in enumerate(p.golpes_por_tramo):
            caja = pygame.Rect(0, 0, 42, 42)
            caja.center = (c.ANCHO / 2 + (i - 4.5) * 50, y)
            color = c.ROJO if golpes else (c.VERDE if i < llego * 10 else (90, 85, 95))
            pygame.draw.rect(self.lienzo, color, caja, border_radius=4)
            pygame.draw.rect(self.lienzo, c.BLANCO, caja, 3, border_radius=4)
        self.texto("BAYÓVAR", c.ANCHO / 2 + 310, y, 22)
        self.texto("Tu camino: verde = limpio, rojo = te golpearon", c.ANCHO / 2, y + 36, 22)

    def pausa(self, volumen):
        self.velo((10, 10, 20), 200)
        self.texto("PAUSA", c.ANCHO / 2, 55, 64)
        self.texto("ESC o clic: seguir   |   Q: menú", c.ANCHO / 2, 108, 28)
        self.lista_poderes()                    # que hace cada poder de las cajas «?»
        self.texto("MÚSICA", c.ANCHO / 2 - 200, 655, 28)
        for i in range(5):                      # 5 rayitas, una por cada 20 %
            rayita = pygame.Rect(c.ANCHO / 2 - 120 + i * 48, 642, 40, 26)
            pygame.draw.rect(self.lienzo, c.VERDE if volumen > i * 0.2 + 0.01 else c.VACIO, rayita, border_radius=4)
        self.texto("(flechas)", c.ANCHO / 2 + 205, 655, 22)

    def mostrar(self, dt):
        self.temblor = max(0.0, self.temblor - dt * 60)
        dx, dy = (random.uniform(-1, 1) * self.temblor for _ in range(2))
        self.pantalla.fill(c.NEGRO)
        self.pantalla.blit(self.lienzo, (dx, dy))
