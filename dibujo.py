"""Todo lo que se ve. Solo lee el estado de partida.py, no lo cambia.

Los sprites (arte/sprites) se generaron con IA y se les quito el fondo verde;
la pista, la perspectiva y las animaciones se calculan aqui.
"""

import math
import random
from pathlib import Path

import pygame

import config as c
from historia import ESCENAS, FOTOS, NOMBRES

SPRITES = Path(__file__).parent / "arte" / "sprites"

# Viaducto del Tren Electrico: concreto, balasto, durmientes y rieles
CONCRETO, CONCRETO_OSCURO, CONCRETO_CLARO = (176, 176, 172), (120, 120, 124), (212, 212, 206)
BALASTO, DURMIENTE, RIEL, BORDE = (138, 130, 120), (112, 82, 58), (215, 218, 228), (90, 90, 96)

# Alto en pixeles de cada obstaculo en z = 0
ALTO_COSA = {"cono": 135, "carretilla": 120, "barrera": 125, "poste": 360}
COLOR_NOMBRE = {"TU": c.AZUL, "tigre_ruge": c.NARANJA, "bayly": (30, 40, 110), "psiquico": (120, 40, 150)}

# color, nombre corto, nombre largo, explicacion
PREMIO = {
    "corazon": (c.ROJO, "+1 VIDA", "CORAZÓN", "Pásale por encima: +1 vida"),
    "escudo": (c.AZUL, "ESCUDO", "ESCUDO", "El próximo golpe no te quita vida"),
    "mentira": (c.AZUL, "¡FALSO!", "¡DESMENTIDO!", "Una fuente seria lo desmiente: el chisme se encoge"),
    "megafono": (c.NARANJA, "RUGIDO", "MEGÁFONO DEL TIGRE", "Si el tigre lo agarra, su zarpazo cae en los 3 carriles"),
}
GRITONES = ("gorra", "audifonos", "abuelo")

# Pintura de cada tren: cuerpo, sombra, techo
TRENES = {
    "verde": ((40, 160, 95), (25, 105, 62), (205, 210, 214)),
    "kitty": ((165, 205, 240), (130, 180, 225), (235, 240, 250)),
    "jimin": ((60, 180, 225), (40, 130, 180), (225, 240, 250)),
}

# Donde va la cara pegada en cada sprite: centro (x, y) y alto, como fraccion del sprite
CARAS = {
    "tigre_corre": (0.5, 0.1, 0.32), "tigre_corre2": (0.5, 0.1, 0.32), "tigre_salta": (0.5, 0.1, 0.3),
    "tigre_lanza": (0.55, 0.11, 0.26), "tigre_ruge": (0.5, 0.16, 0.32), "gatito": (0.5, 0.25, 0.42),
    "bayly": (0.5, 0.14, 0.36), "audifonos": (0.5, 0.15, 0.3), "gorra": (0.5, 0.15, 0.3), "sombra": (0.5, 0.17, 0.3),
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


class Imagenes:
    """Carga cada PNG una vez y guarda en cache sus versiones escaladas."""

    def __init__(self):
        self.originales = {f.stem: pygame.image.load(str(f)).convert_alpha() for f in SPRITES.glob("*.png")}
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


class Dibujo:
    def __init__(self, pantalla):
        self.personaje = "chica"
        self.pantalla = pantalla
        self.lienzo = pygame.Surface((c.ANCHO, c.ALTO))
        self.img = Imagenes()
        self.fondo = self.img.cubrir("fondo")
        nombre = pygame.font.match_font("arialroundedmtbold,arialrounded,verdana,arial")
        self.fuentes = {t: pygame.font.Font(nombre, t) for t in (22, 28, 36, 48, 64, 80, 96, 130)}
        self.temblor = self.avance = self.reloj = 0.0
        self.mensaje, self.mensaje_hasta, self.color_mensaje = "", 0.0, c.BLANCO
        self.particulas = []
        self.grito = None                   # (quien grita, desde cuando)
        self.pos_ella = (c.ANCHO / 2, c.SUELO)

    def texto(self, texto, x, y, tam=36, color=c.BLANCO, borde=True):
        """Texto centrado; el borde oscuro lo hace legible sobre cualquier fondo."""
        fuente = self.fuentes[tam]
        if borde:
            sombra = fuente.render(texto, True, c.NEGRO)
            g = max(2, tam // 14)
            for dx, dy in ((-g, 0), (g, 0), (0, -g), (0, g), (-g, -g), (g, g), (-g, g), (g, -g)):
                self.lienzo.blit(sombra, sombra.get_rect(center=(x + dx, y + dy)))
        imagen = fuente.render(texto, True, color)
        self.lienzo.blit(imagen, imagen.get_rect(center=(x, y)))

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

    def panel(self, rect, color=(20, 18, 30), alfa=190, radio=18):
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
        self.lienzo.blit(img, img.get_rect(center=centro))

    def corazon(self, x, y, e, color):
        for s in (-1, 1):
            pygame.draw.circle(self.lienzo, color, (x + s * 11 * e, y - 7 * e), 13 * e)
        pygame.draw.polygon(self.lienzo, color, [(x - 23 * e, y - 1 * e), (x + 23 * e, y - 1 * e), (x, y + 26 * e)])

    def tecla(self, letra, x, y, color=c.NEGRO):
        caja = pygame.Rect(0, 0, 58 if len(letra) < 3 else 160, 58)
        caja.center = (x, y)
        pygame.draw.rect(self.lienzo, c.BLANCO, caja.inflate(6, 6), border_radius=12)
        pygame.draw.rect(self.lienzo, color, caja, border_radius=10)
        self.texto(letra, x, y + 1, 28, c.BLANCO, borde=False)

    def etiqueta(self, texto, x, y, color):
        ancho = self.fuentes[28].size(texto)[0] + 26
        caja = pygame.Rect(0, 0, ancho, 38)
        caja.center = (x, y)
        pygame.draw.rect(self.lienzo, color, caja, border_radius=12)
        pygame.draw.polygon(self.lienzo, color, [(x - 9, y + 17), (x + 9, y + 17), (x, y + 30)])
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
        """Caja en perspectiva: costado, techo y frente, con ventanas."""
        cuerpo, sombra, techo = TRENES[tren.pintura]
        z0, z1 = max(tren.z, -3.0), tren.z + c.LARGO_TREN
        if z1 < -3:
            return
        izq, der, alto = tren.carril - 0.42, tren.carril + 0.42, 300

        def punto(k, z, h=0.0):
            x, y, e = proyectar(k, z)
            return x, y - h * e

        if tren.carril != 0:                                   # el costado que mira al centro
            k = der if tren.carril < 0 else izq
            costado = [punto(k, z0), punto(k, z1), punto(k, z1, alto), punto(k, z0, alto)]
            pygame.draw.polygon(self.lienzo, sombra, costado)
            z = z0 + 1.5
            while z < z1 - 2:
                ventana = [punto(k, z, 170), punto(k, z + 2.2, 170), punto(k, z + 2.2, 250), punto(k, z, 250)]
                pygame.draw.polygon(self.lienzo, (40, 50, 70), ventana)
                z += 3.5
        pygame.draw.polygon(self.lienzo, techo, [punto(izq, z0, alto), punto(der, z0, alto), punto(der, z1, alto), punto(izq, z1, alto)])
        if tren.z < -3:
            return
        x0, y0 = punto(izq, z0)
        x1, _ = punto(der, z0)
        e = proyectar(tren.carril, z0)[2]
        frente = pygame.Rect(x0, y0 - alto * e, x1 - x0, alto * e)
        pygame.draw.rect(self.lienzo, cuerpo, frente, border_radius=int(30 * e))
        foto = "foto_tren_" + tren.pintura
        if foto in self.img.originales:                         # foto real pegada en el frente
            self.lienzo.blit(self.img.ajustar(foto, frente.width, frente.height), frente.topleft)
            pygame.draw.rect(self.lienzo, c.BLANCO, frente, max(2, int(8 * e)))
            return
        pygame.draw.rect(self.lienzo, (40, 50, 70), frente.inflate(-50 * e, -170 * e).move(0, -55 * e), border_radius=int(14 * e))
        pygame.draw.rect(self.lienzo, c.BLANCO, (frente.x, frente.bottom - 95 * e, frente.width, 16 * e))
        for lado in (-1, 1):                                    # faros
            pygame.draw.circle(self.lienzo, (255, 240, 150), (frente.centerx + lado * frente.width * 0.32, frente.bottom - 45 * e), 16 * e)
        if tren.pintura == "kitty":                             # lazo
            cx, cy = frente.centerx + frente.width * 0.25, frente.y + 18 * e
            for lado in (-1, 1):
                pygame.draw.polygon(self.lienzo, c.ROJO, [(cx, cy), (cx + lado * 50 * e, cy - 28 * e), (cx + lado * 50 * e, cy + 28 * e)])
            pygame.draw.circle(self.lienzo, c.ROJO, (cx, cy), 14 * e)
        elif tren.pintura == "jimin" and e > 0.25:
            tam = max(t for t in self.fuentes if t <= 48 * e) if 48 * e >= 22 else 22
            self.texto("JIMIN", frente.centerx, frente.bottom - 120 * e, tam, c.BLANCO, borde=False)

    def cosa(self, cosa):
        if cosa.tipo == "tren":
            return self.tren(cosa)
        x, y, e = proyectar(cosa.carril, cosa.z)
        if cosa.z < -2:
            return
        if cosa.tipo in PREMIO:
            return self.premio(cosa.tipo, x, y, e)
        pygame.draw.ellipse(self.lienzo, (90, 85, 80), (x - 70 * e, y - 12 * e, 140 * e, 24 * e))
        self.sprite(cosa.tipo, x, y + 6 * e, ALTO_COSA[cosa.tipo] * e)

    def premio(self, tipo, x, y, e, etiqueta=True):
        color, corto = PREMIO[tipo][:2]
        flota = 12 * math.sin(self.reloj * 5) * e
        cy, r = y - 95 * e + flota, 52 * e
        brillo = pygame.Surface((int(r * 5), int(r * 5)), pygame.SRCALPHA)
        pygame.draw.circle(brillo, (*color, 70), (r * 2.5, r * 2.5), r * (2.0 + 0.2 * math.sin(self.reloj * 8)))
        self.lienzo.blit(brillo, (x - r * 2.5, cy - r * 2.5))
        pygame.draw.circle(self.lienzo, c.BLANCO, (x, cy), r)
        pygame.draw.circle(self.lienzo, color, (x, cy), r, max(2, int(7 * e)))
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
        else:                               # megafono
            pygame.draw.polygon(self.lienzo, c.NARANJA, [(x - 28 * e, y - 10 * e), (x + 24 * e, y - 30 * e), (x + 24 * e, y + 30 * e), (x - 28 * e, y + 10 * e)])
            pygame.draw.rect(self.lienzo, c.NEGRO, (x - 36 * e, y - 12 * e, 12 * e, 24 * e))
            for k in (1, 2):
                pygame.draw.arc(self.lienzo, c.NARANJA, (x + 14 * e, y - (14 + 12 * k) * e, (20 + 12 * k) * e, (28 + 24 * k) * e), -1.0, 1.0, max(2, int(4 * e)))

    def etiqueta_simple(self, texto, x, y, color, tam=28):
        ancho = self.fuentes[tam].size(texto)[0] + 20
        caja = pygame.Rect(0, 0, ancho, tam + 12)
        caja.center = (x, y)
        pygame.draw.rect(self.lienzo, color, caja, border_radius=10)
        pygame.draw.rect(self.lienzo, c.BLANCO, caja, 2, border_radius=10)
        self.texto(texto, x, y + 1, tam, c.BLANCO, borde=False)

    def ella(self, p, x, y):
        figuras = self.quien()
        sube = math.sin(math.pi * (1 - p.ella.salto / c.DURA_SALTO)) * 130 if p.ella.salto > 0 else 0
        pygame.draw.ellipse(self.lienzo, (90, 85, 80), (x - 45, y - 10, 90, 20))
        if p.invulnerable > 0 and int(self.reloj * 16) % 2:      # parpadeo de invulnerabilidad
            return y - 230 - sube
        if p.aviso_no_voltees > 0:
            nombre, espejo = figuras["frente"], False
        elif p.ella.salto > 0:
            nombre, espejo = figuras["salta"], False
        else:
            paso = int(self.reloj * 8) % 2
            nombre = figuras["corre"][paso]
            espejo = paso == 1 and figuras["corre"][0] == figuras["corre"][1]
        # Squash & stretch: estirar al despegar, aplastar al caer
        ancho = alto = 1.0
        if p.ella.salto > c.DURA_SALTO - 0.12:
            ancho, alto = 0.88, 1.14
        elif p.ella.salto == 0 and p.ella.descanso > c.ATERRIZAJE - 0.1 > 0:
            ancho, alto = 1.15, 0.86
        if p.ella.salto == 0:                       # rebote de cada paso
            sube += 7 * abs(math.sin(self.reloj * math.pi * 8 / 2))
        img = self.img.get(nombre, 230, espejo)
        if (ancho, alto) != (1.0, 1.0):
            img = pygame.transform.smoothscale(img, (int(img.get_width() * ancho), int(img.get_height() * alto)))
        rect = img.get_rect(midbottom=(x, y - sube + 8))
        self.lienzo.blit(img, rect)
        if p.escudo:
            burbuja = pygame.Surface((300, 300), pygame.SRCALPHA)
            pygame.draw.circle(burbuja, (*c.AZUL, 60), (150, 150), 140)
            pygame.draw.circle(burbuja, (*c.AZUL, 200), (150, 150), 140, 6)
            self.lienzo.blit(burbuja, (x - 150, rect.centery - 150))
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
        cerca = 1 - p.vidas / c.VIDAS
        x = proyectar(p.tigre.x, 0)[0]
        x = c.ANCHO / 2 + (x - c.ANCHO / 2) * 1.25
        pies = c.ALTO + 60 - 30 * cerca
        alto = 170 + 45 * p.voces + 90 * cerca
        sube = math.sin(math.pi * (1 - p.tigre.salto / c.DURA_SALTO)) * 110 if p.tigre.salto > 0 else 0
        if p.mareo > 0:
            x += 10 * math.sin(self.reloj * 22)
            pies += 40 * min(1.0, p.mareo * 2)
        if p.golpe_visible > 0 or p.carga > 0:          # se inclina hacia el carril objetivo
            x += (proyectar(p.objetivo, 0)[0] - proyectar(p.tigre.x, 0)[0]) * (0.6 if p.golpe_visible > 0 else 0.2)
        if p.golpe_visible > 0:
            nombre, pies, alto = "tigre_lanza", pies - 170, alto * 1.15
        elif p.carga > 0:
            nombre, alto = "tigre_lanza", alto * 1.05
        elif p.tigre.salto > 0:
            nombre = "tigre_salta"
        else:
            nombre = ("tigre_corre", "tigre_corre2")[int(self.reloj * 8) % 2]
        arriba = self.sprite(nombre, x, pies - sube, alto)
        self.pegar_cara(nombre, "cara_alan", 1 + 0.15 * p.voces, 6 * math.sin(self.reloj * 9))
        if p.mareo > 0:                                         # estrellitas
            for i in range(4):
                a = self.reloj * 7 + i * math.pi / 2
                pygame.draw.circle(self.lienzo, (255, 220, 40), (x + 70 * math.cos(a), arriba + 15 + 18 * math.sin(a)), 11)
        nombre = "J2 ¿ALAN?" if p.dos_jugadores else "¿ALAN?"
        self.etiqueta(nombre + (" + RUGIDO" if p.megafono else ""), x, max(arriba - 25, c.SUELO - 40), c.NARANJA)
        if p.mareo > 2:
            self.texto("¿?", x + 80, arriba + 10, 48, c.AZUL)

    def carril_en_peligro(self, p):
        """Pinta de naranja el carril donde caera el zarpazo."""
        if p.carga <= 0 and p.golpe_visible <= 0:
            return
        capa = pygame.Surface((c.ANCHO, c.ALTO), pygame.SRCALPHA)
        for k in ((-1, 0, 1) if p.rugiendo else (p.objetivo,)):
            puntos = [proyectar(k + a, z)[:2] for a, z in ((-0.5, 6), (0.5, 6), (0.5, -12), (-0.5, -12))]
            pygame.draw.polygon(capa, (*c.NARANJA, 200 if p.golpe_visible > 0 else 110), puntos)
        self.lienzo.blit(capa, (0, 0))
        if p.rugiendo and p.carga > 0:
            self.texto("¡RUGIDO! ¡SALTA!", c.ANCHO / 2, 340, 64, c.NARANJA)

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
        for cosa in sorted((x for x in p.cosas if x.z > 0), key=lambda x: -x.z):
            self.cosa(cosa)
        x, y, _ = proyectar(p.ella.x, 0)
        self.pos_ella = (x, y - 110)
        if p.estado == "entrando":
            arriba = self.entrar(p, x, y)
        else:
            arriba = self.ella(p, x, y)
        for cosa in detras:
            self.cosa(cosa)
        self.dibujar_tigre(p)
        if p.estado == "entrando":
            self.texto("¡BAYÓVAR!", c.ANCHO / 2, 160, 96, (255, 220, 40))
            negro = suave((0.45 - p.entrada) / 0.45)          # fundido a negro al cruzar la puerta
            if negro > 0:
                self.velo((0, 0, 0), int(255 * negro))
            return
        self.etiqueta("J1 TÚ" if p.dos_jugadores else "TÚ", x, arriba - 15, c.AZUL)
        self.mover_particulas(dt)
        self.gritando(p)
        self.marcador(p)
        if p.presentando is not None:
            self.presentar(p)
        if p.estado == "intro":
            self.texto("¡CORRE!", c.ANCHO / 2, 250, 130, (255, 220, 40))
        if 0.9 < p.progreso() < 0.97 and p.estado == "carrera":
            self.texto("¡YA CASI! ¡BAYÓVAR!", c.ANCHO / 2, 160, 64, (255, 220, 40))
        if p.aviso_no_voltees > 0 and p.estado == "carrera":
            self.texto("¡NO VOLTEES! Primero llega a Bayóvar", c.ANCHO / 2, 250, 48, c.ROJO)
        if self.reloj < self.mensaje_hasta:          # el letrero baja con easing
            entra = suave((self.reloj - (self.mensaje_hasta - 1.4)) / 0.25)
            self.texto(self.mensaje, c.ANCHO / 2, 150 + 50 * entra, 64, self.color_mensaje)

    def marcador(self, p):
        self.panel(pygame.Rect(16, 14, 360, 70))
        self.texto("J1", 50, 49, 36, c.AZUL)
        for i in range(c.VIDAS):
            self.corazon(105 + i * 55, 47, 0.95, c.ROJO if p.vidas > i else (70, 65, 80))
        # Barra de progreso hacia la torre
        barra = pygame.Rect(c.ANCHO / 2 - 230, 32, 460, 26)
        self.panel(barra.inflate(24, 44))
        pygame.draw.rect(self.lienzo, (70, 65, 80), barra, border_radius=13)
        lleno = barra.copy()
        lleno.width = max(26, int(barra.width * p.progreso()))
        pygame.draw.rect(self.lienzo, c.VERDE, lleno, border_radius=13)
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
        # Estado del tigre
        self.panel(pygame.Rect(c.ANCHO - 316, 14, 300, 70))
        if p.mareo > c.MAREO:
            estado, color = "¡CONFUNDIDO!", c.AZUL
        elif p.mareo > 0:
            estado, color = "¡MAREADO!", (255, 220, 40)
        elif p.puede_atacar():
            estado, color = ("Q S E: ZARPAZO" if p.dos_jugadores else "LISTO"), c.NARANJA
        else:
            estado, color = "preparando...", (200, 190, 200)
            fraccion = 1 - p.recarga / max(p.recarga, p.recarga_total, 0.01)
            pygame.draw.rect(self.lienzo, c.NARANJA, (c.ANCHO - 300, 70, 268 * fraccion, 8), border_radius=4)
        self.texto("J2" if p.dos_jugadores else "¿ALAN?", c.ANCHO - (280 if p.dos_jugadores else 255), 45, 28, c.NARANJA)
        self.texto(estado, c.ANCHO - (150 if p.dos_jugadores else 130), 45, 28, color)

    def presentar(self, p):
        """Foco y explicacion del potenciador que aparece por primera vez."""
        cosa = p.presentando
        x, y, e = proyectar(cosa.carril, cosa.z)
        cy = y - 95 * e
        sombra = pygame.Surface((c.ANCHO, c.ALTO), pygame.SRCALPHA)
        sombra.fill((10, 10, 20, 190))
        pygame.draw.circle(sombra, (0, 0, 0, 0), (x, cy), 120)
        self.lienzo.blit(sombra, (0, 0))
        self.premio(cosa.tipo, x, y, max(e, 0.9), etiqueta=False)
        pygame.draw.circle(self.lienzo, c.BLANCO, (x, cy), 120 + 6 * math.sin(self.reloj * 8), 4)
        color, _, nombre, explica = PREMIO[cosa.tipo]
        if cosa.tipo == "megafono":
            explica = "Es del tigre: su zarpazo caería en los 3 carriles"
        caja = pygame.Rect(0, 0, 900, 140)
        caja.center = (c.ANCHO / 2, 635)
        pygame.draw.rect(self.lienzo, color, caja, border_radius=24)
        pygame.draw.rect(self.lienzo, c.BLANCO, caja, 5, border_radius=24)
        self.texto(nombre, c.ANCHO / 2, 597, 48)
        self.texto(explica, c.ANCHO / 2, 645, 28)
        if cosa.tipo == "megafono":
            self.texto("J1: ¡agárralo tú primero para quitárselo!", c.ANCHO / 2, 680, 28, (255, 220, 40))
        elif cosa.tipo == "corazon":
            self.texto("¡Nuevo!", c.ANCHO / 2, 680, 28, (255, 220, 40))

    def gritando(self, p):
        """Persona que entra por un costado y grita durante la carrera."""
        if not self.grito:
            return
        quien, desde = self.grito
        t = self.reloj - desde
        if t > 2.2:
            self.grito = None
            return
        lado = -1 if quien != "audifonos" else 1
        entra = suave(t / 0.3) - suave((t - 1.8) / 0.4)
        x = c.ANCHO / 2 + lado * (c.ANCHO / 2 + 150 - 330 * entra)
        arriba = self.sprite(quien, x, c.ALTO - 40, 330)
        frase = ("¡LO VIERON EN GRAU!", "¡YO LO VI EN EL VAGÓN!", "¡ESTÁ DETRÁS DE TI!")[min(2, p.gritos - 1)]
        globo = pygame.Rect(0, 0, self.fuentes[28].size(frase)[0] + 40, 70)
        globo.midbottom = (x - lado * 60, arriba + 10)
        globo.clamp_ip(self.lienzo.get_rect())
        pygame.draw.rect(self.lienzo, c.BLANCO, globo, border_radius=24)
        pygame.draw.rect(self.lienzo, c.NEGRO, globo, 4, border_radius=24)
        self.texto(frase, globo.centerx, globo.centery, 28, c.NEGRO, borde=False)
        if t < 1.4:
            self.texto(f"¡EL CHISME CRECE! {p.voces}/3 voces", c.ANCHO / 2, 250, 48, c.NARANJA)

    def chispas(self, x, y, color, n=18, fuerza=420, tam=8, gravedad=900):
        for _ in range(n):
            a = random.uniform(0, 2 * math.pi)
            v = random.uniform(0.3, 1) * fuerza
            self.particulas.append(Particula(x, y, math.cos(a) * v, math.sin(a) * v - fuerza * 0.4,
                                             random.uniform(0.4, 0.8), color, tam * random.uniform(0.6, 1.3), gravedad))

    def confeti(self, n=6):
        colores = (c.ROJO, c.AZUL, c.NARANJA, c.VERDE, (255, 220, 40), c.BLANCO)
        for _ in range(n):
            self.particulas.append(Particula(random.uniform(0, c.ANCHO), -20, random.uniform(-60, 60),
                                             random.uniform(100, 260), 4.0, random.choice(colores), 9, 40))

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
        self.texto("NO VOLTEES", c.ANCHO / 2, 110, 130, (255, 220, 40))
        self.texto("Tres personas hacen un tigre", c.ANCHO / 2, 195, 36)
        for i, nombre in enumerate(("1 JUGADOR", "2 JUGADORES")):
            x, marcado = c.ANCHO / 2 + (-210, 210)[i], dos == bool(i)
            caja = pygame.Rect(0, 0, 360, 84)
            caja.center = (x, 600)
            pygame.draw.rect(self.lienzo, c.AZUL if marcado else c.NEGRO, caja, border_radius=20)
            pygame.draw.rect(self.lienzo, c.BLANCO, caja, 4 if marcado else 2, border_radius=20)
            self.texto(nombre, x, 601, 36, c.BLANCO, borde=False)
        if int(self.reloj * 2) % 2:
            self.texto("FLECHAS: elegir   |   ESPACIO: empezar", c.ANCHO / 2, 680, 28)
        if record:
            self.texto(f"Récord: {record:.1f} s", c.ANCHO - 130, 30, 22)

    def elegir(self):
        self.poner_fondo(self.fondo)
        self.texto("¿CON QUIÉN CORRES?", c.ANCHO / 2, 90, 64)
        for i, (quien, figura) in enumerate((("chica", "chica_frente"), ("chico", "chico_frente"))):
            x, marcado = c.ANCHO / 2 + (-230, 230)[i], self.personaje == quien
            caja = pygame.Rect(0, 0, 330, 440)
            caja.center = (x, 400)
            self.panel(caja, c.AZUL if marcado else (20, 18, 30), 230 if marcado else 150, 26)
            pygame.draw.rect(self.lienzo, c.BLANCO, caja, 5 if marcado else 2, border_radius=26)
            self.sprite(figura, x, 540, 330)
            self.texto(quien.upper(), x, 580, 48)
        self.texto("FLECHAS: elegir   |   ESPACIO: seguir", c.ANCHO / 2, 680, 28)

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
        for nombre, x, alto in escena["personajes"]:
            figura = self.quien()["frente"] if nombre == "TU" else nombre
            salto = 10 * abs(math.sin(self.reloj * 10)) if nombre == quien_habla else 0
            self.sprite(figura, x, 560 - salto, alto)
            if nombre == "bayly":
                self.pegar_cara("bayly", "cara_bayly")
            elif nombre == "tigre_ruge":
                self.pegar_cara("tigre_ruge", "cara_alan")
        if escena.get("controles"):
            for i, t in enumerate(("<", ">", "^")):
                self.tecla(t, 310 + i * 70, 200, c.AZUL)
            if dos:
                for i, t in enumerate("ADWQSE"):
                    self.tecla(t, 760 + i * 66, 200, c.NARANJA)
        caja = pygame.Rect(40, 560, c.ANCHO - 80, 145)
        pygame.draw.rect(self.lienzo, (250, 248, 240), caja, border_radius=22)
        pygame.draw.rect(self.lienzo, c.NEGRO, caja, 5, border_radius=22)
        texto = escena["lineas"][n_linea][1]
        if quien_habla == "tigre_ruge" and not dos:
            texto = "En este modo, la computadora es el tigre. ¡Corre y no te dejes alcanzar!"
        if quien_habla in NOMBRES:
            nombre = NOMBRES[quien_habla]
            ancho = self.fuentes[28].size(nombre)[0] + 34
            etiqueta = pygame.Rect(70, 538, ancho, 44)
            pygame.draw.rect(self.lienzo, COLOR_NOMBRE[quien_habla], etiqueta, border_radius=14)
            self.texto(nombre, etiqueta.centerx, etiqueta.centery + 1, 28, c.BLANCO, borde=False)
        self.parrafo(texto[:letras], 80, 598, c.ANCHO - 230, 36, c.NEGRO)
        if letras >= len(texto) and int(self.reloj * 3) % 2:
            self.texto("ESPACIO >>", c.ANCHO - 150, 680, 28, c.NEGRO, borde=False)
        self.texto("ENTER: saltar historia", c.ANCHO - 140, 24, 22)

    def tele(self):
        """Marco de noticiero: oscurece el fondo y pone el cintillo EN VIVO."""
        self.velo((15, 15, 35), 170)
        pygame.draw.rect(self.lienzo, (40, 40, 50), (20, 20, c.ANCHO - 40, 520), 14, border_radius=26)
        pygame.draw.rect(self.lienzo, c.ROJO, (60, 50, 170, 50), border_radius=8)
        self.texto("EN VIVO", 145, 76, 28, c.BLANCO, borde=False)
        pygame.draw.rect(self.lienzo, (250, 210, 40), (250, 50, c.ANCHO - 310, 50), border_radius=8)
        self.texto("ÚLTIMO MINUTO: ¿ALAN ESTÁ VIVO?", 250 + (c.ANCHO - 310) / 2, 76, 28, c.NEGRO, borde=False)

    def fotos(self, n_linea):
        """Tres polaroids con la cara de Alan mal pegada; la tercera es el michi."""
        self.velo((15, 15, 35), 150)
        for i, (cuerpo, pie) in enumerate(FOTOS):
            if n_linea == 0 and i == 2:
                continue
            x, angulo = 260 + i * 380, (-6, 4, -3)[i]
            foto = pygame.Surface((300, 360), pygame.SRCALPHA)
            foto.fill((245, 242, 235))
            pygame.draw.rect(foto, (120, 130, 140), (20, 20, 260, 260))
            self.lienzo, lienzo = foto, self.lienzo         # dibujar el sprite dentro de la foto
            self.sprite(cuerpo, 150, 275, 240 if cuerpo != "gatito" else 180)
            self.pegar_cara(cuerpo, "cara_alan", 1.1, 8)
            self.texto(pie, 150, 318, 28, c.NEGRO, borde=False)
            self.lienzo = lienzo
            foto = pygame.transform.rotozoom(foto, angulo, 1.0)
            self.lienzo.blit(foto, foto.get_rect(center=(x, 300)))

    RETRACTA = ("Lo leí en un grupo de WhatsApp...", "Bueno... era un señor de terno.", "Yo grité porque ellos gritaban...")
    GRITAN = ("¡LO VIERON!", "¡ESTÁ VIVO!", "¡NO VOLTEES!")

    def globo(self, texto, x, y, tachado=False, tam=28):
        ancho = self.fuentes[tam].size(texto)[0] + 34
        caja = pygame.Rect(0, 0, ancho, tam + 30)
        caja.midbottom = (max(ancho / 2 + 8, min(c.ANCHO - ancho / 2 - 8, x)), y)
        pygame.draw.rect(self.lienzo, c.BLANCO, caja, border_radius=20)
        pygame.draw.rect(self.lienzo, c.NEGRO, caja, 4, border_radius=20)
        pygame.draw.polygon(self.lienzo, c.BLANCO, [(x - 10, caja.bottom - 3), (x + 10, caja.bottom - 3), (x, caja.bottom + 16)])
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
        pygame.draw.rect(self.lienzo, (250, 210, 40), (0, c.ALTO - 190, c.ANCHO, 14))     # linea amarilla del anden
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
        # El tigre se achica y palidece con cada mirada
        avance = min(3, 3 - p.miradas_necesarias() + p.miradas)   # 0 = tigre completo, 3 = gatito
        alto = self.tamano_tigre(avance)
        temblor = 0
        if p.aviso > 0:
            alto *= 1.06
            brillo = pygame.Surface((alto * 1.4, alto * 1.4), pygame.SRCALPHA)
            pygame.draw.circle(brillo, (*c.NARANJA, 90), (alto * 0.7, alto * 0.7), alto * 0.62)
            self.lienzo.blit(brillo, (930 - alto * 0.7, 700 - alto * 1.1))
        if p.rugido > 0:
            alto *= 1.15
            temblor = 8 * math.sin(self.reloj * 60)
        self.sprite("tigre_ruge", 930 + temblor, 705, alto, alfa=(255, 225, 190, 150)[avance])
        # Cada mirada despega un poco mas la foto pegada
        self.pegar_cara("tigre_ruge", "cara_alan", 1.0, (0, 14, 32, 60)[avance], 12 * avance, 10 * avance)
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
        if p.estado == "duda":
            self.velo((10, 10, 20), 90)
            if p.duda > c.DURA_DUDA - 0.4:                # fundido desde negro
                self.velo((0, 0, 0), int(255 * (p.duda - (c.DURA_DUDA - 0.4)) / 0.4))
            caja = pygame.Rect(40, 575, c.ANCHO - 80, 120)
            pygame.draw.rect(self.lienzo, (250, 248, 240), caja, border_radius=22)
            pygame.draw.rect(self.lienzo, c.NEGRO, caja, 5, border_radius=22)
            etiqueta = pygame.Rect(70, 553, 80, 44)
            pygame.draw.rect(self.lienzo, c.AZUL, etiqueta, border_radius=14)
            self.texto("TÚ", etiqueta.centerx, etiqueta.centery + 1, 28, c.BLANCO, borde=False)
            self.globo("¡DEMUÉSTRENLO, PUES, IMBÉCILES!", 930, 300, tam=36)
            linea = "Me dijeron: no voltees..." if p.duda > 1.6 else "Eso vine a hacer. Voy a verificarlo."
            self.parrafo(linea, 80, 615, c.ANCHO - 200, 36, c.NEGRO)
            self.texto("¡LLEGASTE A BAYÓVAR!", c.ANCHO / 2, 70, 64, (255, 220, 40))

    def marcador_torre(self, p, arriba):
        if p.estado != "torre":
            return
        n = p.miradas_necesarias()
        self.texto(f"MÍRALO {n} {'VEZ' if n == 1 else 'VECES'}", c.ANCHO / 2, 36, 36, (255, 220, 40))
        for i in range(n):
            x = c.ANCHO / 2 + (i - (n - 1) / 2) * 90
            lleno = p.miradas > i
            pygame.draw.ellipse(self.lienzo, c.BLANCO if lleno else (70, 65, 80), (x - 34, 66, 68, 40))
            pygame.draw.ellipse(self.lienzo, c.NEGRO, (x - 34, 66, 68, 40), 4)
            if lleno:
                pygame.draw.circle(self.lienzo, c.AZUL, (x, 86), 13)
        # Tiempo restante
        resto = max(0.0, 1 - p.t_torre / c.TIEMPO_TORRE)
        pygame.draw.rect(self.lienzo, (70, 65, 80), (c.ANCHO / 2 - 140, 118, 280, 10), border_radius=5)
        pygame.draw.rect(self.lienzo, c.ROJO if resto < 0.35 else c.BLANCO, (c.ANCHO / 2 - 140, 118, 280 * resto, 10), border_radius=5)
        if p.rugido > 0:
            self.texto("¡ESPERA!", 540, arriba - 40, 64, c.ROJO)
        elif p.bloqueo <= 0:
            latido = 1 + 0.08 * math.sin(self.reloj * 10)
            caja = pygame.Rect(0, 0, 230 * latido, 64 * latido)
            caja.center = (540, arriba - 50)
            pygame.draw.rect(self.lienzo, c.BLANCO, caja.inflate(8, 8), border_radius=14)
            pygame.draw.rect(self.lienzo, c.AZUL, caja, border_radius=12)
            self.texto("ESPACIO", 540, arriba - 49, 36, c.BLANCO, borde=False)
            if p.miradas == 0:
                self.texto("¡AHORA SÍ: VOLTEA!", 540, arriba - 110, 48, (255, 220, 40))
        if p.dos_jugadores:
            self.panel(pygame.Rect(c.ANCHO - 330, 150, 314, 80))
            self.texto("J2 [S] RUGE", c.ANCHO - 173, 175, 28, c.NARANJA)
            self.texto("si te mira, se asusta", c.ANCHO - 173, 208, 22)

    def victoria(self, p, t, record):
        """El tigre salta, se vuelve gatito en el aire y cae a sus pies."""
        self.reloj += 1 / c.FPS
        self.escenario_torre()
        figuras = self.quien()
        self.sprite(figuras["frente"], 450, 700, 360)
        if t < 1.0:                                     # tigre y gatito se alternan mientras se encoge
            k = suave(min(1.0, max(0.0, (t - 0.3) / 0.7)))
            x, pies = 930 + (620 - 930) * k, 705 - 220 * math.sin(math.pi * k)
            alto = 240 + (110 - 240) * k
            nombre = "tigre_lanza" if t < 0.3 or int(t / 0.08) % 2 else "gatito"
            self.sprite(nombre, x, pies, alto)
            self.pegar_cara(nombre, "cara_alan", 1.0, 400 * t, 0, 300 * t * t)
            if 0.3 <= t < 0.32:
                self.chispas(x, pies - alto / 2, c.NARANJA, 50, 600, 12)
        else:
            rebote = 10 * abs(math.sin(self.reloj * 6)) if t > 1.6 else 0
            self.sprite("gatito", 620, 705 - rebote, 120)
            if 1.1 < t < 2.2:
                self.texto("...miau", 640, 540, 36)
        if t < 0.3:                                     # fogonazo blanco
            self.velo((255, 255, 255), int(255 * (1 - t / 0.3)))
        if t > 1.6:
            self.confeti(4)
            entra = suave((t - 1.6) / 0.3)
            self.texto("¡ERA UN MICHI CON FOTO!", c.ANCHO / 2, 40 + 50 * entra, 80, (255, 220, 40))
        self.mover_particulas(1 / c.FPS)
        frases = ("Yo solo repetí...", "Yo le creí a él...", "¡Ay, mi michi! Ahí estabas.")
        for i, quien in enumerate(GRITONES):
            desde = 2.2 + i * 0.9
            if t < desde:
                continue
            entra = suave((t - desde) / 0.35)
            x = 820 + i * 170 + (1 - entra) * 500
            self.sprite(quien, x, 705, 250)
            habla = t < 5.2 and (i == 2 or t < desde + 0.9)     # una frase a la vez
            if habla:
                self.globo(frases[i], x, 705 - 260, tam=28)
        if t > 5.2:
            self.panel(pygame.Rect(140, 170, c.ANCHO - 280, 150))
            self.texto("Que lo digan tres no lo hace verdad.", c.ANCHO / 2, 215, 48)
            if p.dos_jugadores:
                self.texto("GANA J1: miró con sus propios ojos", c.ANCHO / 2, 280, 36, c.AZUL)
            else:
                self.texto(f"{p.t:.1f} s   |   récord {record:.1f} s", c.ANCHO / 2, 280, 36)
            self.resultado(p, 365)
            self.texto("ENTER: otra vez", c.ANCHO / 2, 415, 28)
        elif p.dos_jugadores and t > 4.0:
            self.globo("J2: Miau. Ustedes me hicieron grande.", 620, 560, tam=28)

    def derrota(self, p, t):
        self.reloj += 1 / c.FPS
        if p.como_perdio == "vidas":
            self.poner_fondo(self.fondo)
            self.velo((80, 0, 10), 120)
            if t < 1.6:
                self.sprite("tigre_ruge", 760, 720, 320 + 300 * suave(t / 0.5))
                self.pegar_cara("tigre_ruge", "cara_alan")
                self.texto("¡TE ALCANZÓ EL CHISME!", c.ANCHO / 2, 90, 80, c.ROJO)
            else:
                if t < 1.9:
                    self.velo((0, 0, 0), 255)
                    self.texto("Miau.", c.ANCHO / 2, c.ALTO / 2, 64)
                    return
                self.sprite("gatito", 760, 700, 150)
                self.pegar_cara("gatito", "cara_alan", 1.0, -20)
                self.sprite(self.quien()["frente"], 420, 690, 340)
                self.texto("...¿era un gatito?", c.ANCHO / 2, 90, 64, (255, 220, 40))
                self.texto("Si nadie voltea, el rumor sigue corriendo.", c.ANCHO / 2, 170, 36)
                self.texto(f"Te faltaba {round((1 - p.progreso()) * 100)}% para Bayóvar", c.ANCHO / 2, 225, 36, c.BLANCO)
        else:                                           # derrota por sustos o tiempo
            self.escenario_torre()
            self.sprite("sombra", 900, 720, 520 + 200 * suave(t / 1.0), alfa=210)
            self.pegar_cara("sombra", "cara_alan")
            arriba = self.sprite(self.quien()["frente"], 420, 700, 340)
            if t > 0.8:
                self.globo("¡ALAN ESTÁ VIVO! ¡YO LO SENTÍ!", 420, arriba - 10, tam=28)
            self.texto("No te atreviste a voltear", c.ANCHO / 2, 70, 64, c.ROJO)
            if t > 1.4:
                self.texto("Ahora tú eres la cuarta voz.", c.ANCHO / 2, 140, 48, (255, 220, 40))
        if p.dos_jugadores and t > 1.9:
            self.texto("GANA J2: el rumor", c.ANCHO / 2, 290, 36, c.NARANJA)
        if t > 1.9:
            self.resultado(p, 640)
        if t > 1:
            self.texto("ENTER: otra vez", c.ANCHO / 2, 695, 28)

    def resultado(self, p, y):
        """El camino en 10 cuadros: rojo = hubo golpe, verde = recorrido limpio."""
        llego = p.progreso()
        for i, golpes in enumerate(p.golpes_por_tramo):
            caja = pygame.Rect(0, 0, 42, 42)
            caja.center = (c.ANCHO / 2 + (i - 4.5) * 50, y)
            color = c.ROJO if golpes else (c.VERDE if i < llego * 10 else (90, 85, 95))
            pygame.draw.rect(self.lienzo, color, caja, border_radius=8)
            pygame.draw.rect(self.lienzo, c.BLANCO, caja, 3, border_radius=8)
        self.texto("BAYÓVAR", c.ANCHO / 2 + 310, y, 22)

    def pausa(self):
        self.velo((10, 10, 20), 170)
        self.texto("PAUSA", c.ANCHO / 2, 300, 96)
        self.texto("ESC: seguir   |   Q: menú", c.ANCHO / 2, 400, 36)

    def mostrar(self, dt):
        self.temblor = max(0.0, self.temblor - dt * 30)
        dx, dy = (random.uniform(-1, 1) * self.temblor for _ in range(2))
        self.pantalla.fill(c.NEGRO)
        self.pantalla.blit(self.lienzo, (dx, dy))
