"""Dibuja la partida. Version prototipo: solo figuras simples, sin imagenes."""

import math
import random

import pygame

import config as c

NOMBRES_VOZ = ("gorra", "audifonos", "paraguas")

ROJO = (225, 45, 60)

# Verde = prueba. Azul = ayuda a ella. Naranja = ayuda al tigre.
PREMIOS = {"prueba": (c.VERDE, "PRUEBA"), "cafe": (c.AZUL, "CAFÉ"), "escudo": (c.AZUL, "ESCUDO"), "corazon": (c.AZUL, "VIDA"),
           "megafono": (c.NARANJA, "RUGIDO"), "garra": (c.NARANJA, "GARRA")}


camino = {"curva": 0.0, "subida": 0.0}


def proyectar(carril, z):
    """De la pista (carril, distancia) a la pantalla (x, y, escala).

    Es la proyeccion en perspectiva: lo que esta al doble de lejos se ve a la mitad.
    """
    escala = c.FOCO / (c.FOCO + z)
    x = c.ANCHO / 2 + carril * c.ANCHO_CARRIL * escala
    y = c.HORIZONTE + (c.SUELO - c.HORIZONTE) * escala
    if z > 0:       # curvas y subidas: lo lejano se desplaza con el cuadrado de la distancia
        x += camino["curva"] * z * z * escala
        y -= camino["subida"] * z * z * escala
    return x, y, escala


class Dibujo:
    def __init__(self, pantalla):
        self.pantalla = pantalla
        self.lienzo = pygame.Surface((c.ANCHO, c.ALTO))
        self.fuentes = {t: pygame.font.Font(None, t) for t in (30, 40, 54, 80, 170)}
        self.temblor = 0.0
        self.avance = 0.0
        self.reloj = 0.0
        self.mensaje, self.mensaje_hasta, self.color_mensaje = "", 0.0, c.VERDE

    # ---------- piezas basicas ----------

    def texto(self, texto, x, y, tam=40, color=c.TINTA):
        imagen = self.fuentes[tam].render(texto, True, color)
        self.lienzo.blit(imagen, imagen.get_rect(center=(x, y)))

    def globo(self, texto, x, y):
        ancho = self.fuentes[54].size(texto)[0] + 50
        x = max(ancho / 2 + 10, min(c.ANCHO - ancho / 2 - 10, x))
        caja = pygame.Rect(0, 0, ancho, 70)
        caja.center = (x, y)
        pygame.draw.rect(self.lienzo, c.NARANJA, caja, border_radius=20)
        self.texto(texto, x, y, 54, c.CREMA)

    def tecla(self, letra, x, y, encendida=True, color=c.TINTA):
        caja = pygame.Rect(0, 0, 64 if len(letra) < 3 else 170, 64)
        caja.center = (x, y)
        pygame.draw.rect(self.lienzo, color if encendida else c.GRIS_CLARO, caja, border_radius=12)
        if letra in "<>^":
            puntos = {"<": [(-14, 0), (10, -14), (10, 14)], ">": [(14, 0), (-10, -14), (-10, 14)],
                      "^": [(0, -14), (-14, 10), (14, 10)]}[letra]
            pygame.draw.polygon(self.lienzo, c.CREMA, [(x + dx, y + dy) for dx, dy in puntos])
        else:
            self.texto(letra, x, y, 40, c.CREMA if encendida else c.GRIS)

    def persona(self, x, y, e, cuerpo=c.GRIS, quien=None, grita=False, mochila=False, frente=True):
        """(x, y) son los pies; e es la escala."""
        paso = math.sin(self.reloj * 14) * 16 * e
        for lado in (-1, 1):
            pygame.draw.line(self.lienzo, c.TINTA, (x + 10 * lado * e, y - 60 * e),
                             (x + 14 * lado * e, y - max(0, paso * lado)), max(2, int(13 * e)))
        pygame.draw.rect(self.lienzo, cuerpo, (x - 27 * e, y - 130 * e, 54 * e, 75 * e), border_radius=int(10 * e))
        pygame.draw.circle(self.lienzo, c.TINTA if not frente else (205, 160, 125), (x, y - 153 * e), 24 * e)
        if mochila:
            pygame.draw.rect(self.lienzo, c.AMARILLO, (x - 22 * e, y - 125 * e, 44 * e, 56 * e), border_radius=int(9 * e))
            if not frente:
                pygame.draw.line(self.lienzo, c.TINTA, (x, y - 155 * e), (x + paso, y - 118 * e), max(2, int(12 * e)))
        if grita:
            pygame.draw.circle(self.lienzo, c.TINTA, (x, y - 145 * e), 8 * e)
        if quien == "gorra":
            pygame.draw.rect(self.lienzo, c.TINTA, (x - 26 * e, y - 180 * e, 62 * e, 18 * e))
        elif quien == "audifonos":
            for lado in (-1, 1):
                pygame.draw.circle(self.lienzo, c.TINTA, (x + 25 * lado * e, y - 152 * e), 11 * e)
            pygame.draw.circle(self.lienzo, c.TINTA, (x, y - 155 * e), 30 * e, max(2, int(5 * e)), True, True)
        elif quien == "paraguas":
            pygame.draw.line(self.lienzo, c.TINTA, (x, y - 110 * e), (x, y - 235 * e), max(2, int(5 * e)))
            pygame.draw.polygon(self.lienzo, c.TINTA, [(x - 70 * e, y - 200 * e), (x, y - 255 * e), (x + 70 * e, y - 200 * e)])

    def gato(self, x, y, e, color):
        pygame.draw.ellipse(self.lienzo, color, (x - 40 * e, y - 75 * e, 80 * e, 75 * e))
        pygame.draw.circle(self.lienzo, color, (x, y - 95 * e), 36 * e)
        for s in (-1, 1):
            pygame.draw.polygon(self.lienzo, color, [(x + 34 * s * e, y - 102 * e), (x + 30 * s * e, y - 152 * e),
                                                     (x + 6 * s * e, y - 125 * e)])
        pygame.draw.arc(self.lienzo, color, (x + 20 * e, y - 80 * e, 60 * e, 75 * e), -1.5, 1.8, max(2, int(10 * e)))

    def corazon(self, x, y, e, color):
        for s in (-1, 1):
            pygame.draw.circle(self.lienzo, color, (x + s * 11 * e, y - 7 * e), 13 * e)
        pygame.draw.polygon(self.lienzo, color, [(x - 23 * e, y - 1 * e), (x + 23 * e, y - 1 * e), (x, y + 26 * e)])

    def etiqueta(self, texto, x, y, color):
        ancho = self.fuentes[40].size(texto)[0] + 28
        caja = pygame.Rect(0, 0, ancho, 40)
        caja.center = (x, y)
        pygame.draw.rect(self.lienzo, color, caja, border_radius=12)
        pygame.draw.polygon(self.lienzo, color, [(x - 10, y + 18), (x + 10, y + 18), (x, y + 32)])
        self.texto(texto, x, y + 1, 40, c.CREMA)

    def tigre(self, x, y, e, voces, agachado=False):
        """El tigre visto de espaldas: una sombra que crece con cada voz."""
        e *= (0.62, 0.62, 0.8, 1.0)[voces]
        alto = 0.72 if agachado else 1.0
        paso = math.sin(self.reloj * 16) * 14 * e
        capa = pygame.Surface((int(420 * e), int(340 * e)), pygame.SRCALPHA)
        cx, piso = 210 * e, 330 * e
        tinta = (*c.TINTA, (150, 150, 215, 255)[voces])
        for s in (-1, 1):
            pygame.draw.ellipse(capa, tinta, (cx + s * 62 * e - 34 * e, piso - 75 * e + max(0, paso * s) - 14 * e, 68 * e, 75 * e))
        pygame.draw.ellipse(capa, tinta, (cx - 92 * e, piso - 205 * e * alto, 184 * e, 175 * e * alto))
        cabeza = piso - 215 * e * alto
        pygame.draw.circle(capa, tinta, (cx, cabeza), 62 * e)
        for s in (-1, 1):
            pygame.draw.circle(capa, tinta, (cx + s * 46 * e, cabeza - 48 * e), 24 * e)
        pygame.draw.arc(capa, tinta, (cx + 50 * e, piso - 250 * e, 120 * e, 190 * e), -1.5, 1.7, max(3, int(20 * e)))
        if voces >= 2:
            for i in range(3):
                w = (70 - 12 * i) * e
                yy = piso - (165 - 38 * i) * e * alto
                pygame.draw.line(capa, c.NARANJA, (cx - w, yy), (cx - w * 0.35, yy + 12 * e), max(2, int(11 * e)))
                pygame.draw.line(capa, c.NARANJA, (cx + w, yy), (cx + w * 0.35, yy + 12 * e), max(2, int(11 * e)))
        if voces == 3:
            for s in (-1, 1):
                for i in range(3):
                    ux = cx + s * 62 * e + (i - 1) * 20 * e
                    pygame.draw.polygon(capa, c.NARANJA, [(ux - 7 * e, piso - 62 * e), (ux + 7 * e, piso - 62 * e), (ux, piso - 98 * e)])
        self.lienzo.blit(capa, (x - cx, y - piso))
        return y - piso + cabeza - 75 * e

    # ---------- la carrera ----------

    def escenario(self, oscuro=False):
        self.lienzo.fill(c.CREMA)
        if oscuro:
            pygame.draw.rect(self.lienzo, c.GRIS, (0, 0, c.ANCHO, c.HORIZONTE))
        paisaje = []
        for i in range(10):
            z = (i * 14 - self.avance) % 140 - 6
            paisaje += [(z, lado, i) for lado in (-1, 1)]
        for z, lado, i in sorted(paisaje, reverse=True):
            x, y, e = proyectar(lado * 2.7, z)
            if (i + (lado > 0)) % 3 == 0:
                caja = (x - (330 * e if lado < 0 else 0), y - 420 * e, 330 * e, 420 * e)
                pygame.draw.rect(self.lienzo, c.GRIS_CLARO, caja)
                pygame.draw.rect(self.lienzo, c.TINTA, caja, 2)
            else:
                pygame.draw.line(self.lienzo, c.TINTA, (x, y), (x, y - 190 * e), max(1, int(18 * e)))
                pygame.draw.circle(self.lienzo, c.GRIS, (x, y - 240 * e), 95 * e)
        tramos = [-12, -6, 0, 4, 9, 15, 23, 33, 46, 62, 82, 106, 135, 170]
        izquierda = [proyectar(-1.5, z)[:2] for z in tramos]
        derecha = [proyectar(1.5, z)[:2] for z in tramos]
        pygame.draw.polygon(self.lienzo, (226, 212, 185), izquierda + derecha[::-1])
        for i in range(13):
            z = (i * 12 - self.avance) % 156 - 12
            pygame.draw.line(self.lienzo, c.GRIS_CLARO, proyectar(-1.5, z)[:2], proyectar(1.5, z)[:2], 3)
        for k in (-1.5, -0.5, 0.5, 1.5):
            pygame.draw.lines(self.lienzo, c.TINTA, False, [proyectar(k, z)[:2] for z in tramos], 3)

    def cosa(self, cosa):
        x, y, e = proyectar(cosa.carril, cosa.z)
        tipo = cosa.tipo
        if tipo == "cono":
            pygame.draw.polygon(self.lienzo, c.TINTA, [(x - 45 * e, y), (x + 45 * e, y), (x, y - 95 * e)])
            pygame.draw.line(self.lienzo, c.CREMA, (x - 20 * e, y - 43 * e), (x + 20 * e, y - 43 * e), max(1, int(12 * e)))
        elif tipo in ("banca", "valla"):
            ancho = 88 if tipo == "banca" else 116
            for alto in (45, 80):
                pygame.draw.rect(self.lienzo, c.TINTA, (x - ancho * e, y - alto * e, 2 * ancho * e, 18 * e))
            for lado in (-0.8, 0.7):
                pygame.draw.rect(self.lienzo, c.TINTA, (x + lado * ancho * e, y - 80 * e, 12 * e, 80 * e))
        elif tipo == "quiosco":
            pygame.draw.rect(self.lienzo, c.GRIS, (x - 100 * e, y - 230 * e, 200 * e, 230 * e))
            pygame.draw.rect(self.lienzo, c.TINTA, (x - 112 * e, y - 260 * e, 224 * e, 50 * e))
            pygame.draw.rect(self.lienzo, c.TINTA, (x - 72 * e, y - 180 * e, 144 * e, 75 * e))
        elif tipo == "chismoso":
            pygame.draw.line(self.lienzo, c.TINTA, (x - 90 * e, y - 120 * e), (x + 90 * e, y - 120 * e), max(2, int(14 * e)))
            self.persona(x, y, e * 1.15, grita=True)
        else:
            self.premio(tipo, x, y - 70 * e + math.sin(self.reloj * 6) * 8 * e, e)

    def premio(self, tipo, x, y, e):
        """Lo que se recoge, siempre con su nombre escrito."""
        color, nombre = PREMIOS[tipo]
        if tipo == "prueba":                    # una columna de luz: es lo mas importante de la pista
            luz = pygame.Surface((max(1, int(110 * e)), int(420 * e) + 1), pygame.SRCALPHA)
            luz.fill((*c.VERDE, 70))
            self.lienzo.blit(luz, (x - 55 * e, y - 370 * e))
        pygame.draw.circle(self.lienzo, c.CREMA, (x, y), 62 * e)
        pygame.draw.circle(self.lienzo, color, (x, y), 62 * e, max(2, int(8 * e)))
        g = max(2, int(9 * e))
        if tipo == "prueba":                    # lupa
            pygame.draw.circle(self.lienzo, color, (x - 8 * e, y - 8 * e), 24 * e, g)
            pygame.draw.line(self.lienzo, color, (x + 9 * e, y + 9 * e), (x + 32 * e, y + 32 * e), g)
        elif tipo == "cafe":
            pygame.draw.rect(self.lienzo, color, (x - 25 * e, y - 18 * e, 40 * e, 42 * e))
            pygame.draw.circle(self.lienzo, color, (x + 18 * e, y), 13 * e, g)
        elif tipo == "escudo":
            pygame.draw.polygon(self.lienzo, color, [(x - 28 * e, y - 28 * e), (x + 28 * e, y - 28 * e), (x + 24 * e, y + 10 * e),
                                                     (x, y + 34 * e), (x - 24 * e, y + 10 * e)])
        elif tipo == "corazon":
            self.corazon(x, y, 1.15 * e, color)
        elif tipo == "garra":
            for s in (-1, 0, 1):
                pygame.draw.line(self.lienzo, color, (x + (s * 19 + 9) * e, y - 30 * e), (x + (s * 19 - 9) * e, y + 30 * e), g)
        else:
            pygame.draw.polygon(self.lienzo, color, [(x - 30 * e, y - 8 * e), (x + 26 * e, y - 30 * e), (x + 26 * e, y + 30 * e), (x - 30 * e, y + 8 * e)])
        if e > 0.3:
            self.texto(nombre, x, y - 84 * e, 40 if e > 0.6 else 30, color)

    def marcador(self, p):
        # Jugador 1: vidas y pruebas
        pygame.draw.rect(self.lienzo, c.AZUL, (20, 14, 430, 112), border_radius=16)
        self.texto("J1", 55, 42, 40, c.CREMA)
        for i in range(c.VIDAS):
            self.corazon(110 + i * 52, 40, 0.9, ROJO if p.vidas > i else (25, 65, 135))
        self.texto("VIDAS", 375, 42, 40, c.CREMA)
        for i in range(3):
            x, lleno = 110 + i * 52, p.pruebas > i
            pygame.draw.circle(self.lienzo, c.VERDE if lleno else (25, 65, 135), (x, 94), 20)
            if lleno:
                pygame.draw.lines(self.lienzo, c.CREMA, False, [(x - 9, 94), (x - 2, 102), (x + 10, 86)], 5)
        self.texto(f"PRUEBAS {p.pruebas}/3", 340, 95, 40, c.CREMA)
        # Jugador 2: en que estado esta su ataque
        x0 = c.ANCHO - 450
        pygame.draw.rect(self.lienzo, c.NARANJA, (x0, 14, 430, 112), border_radius=16)
        self.texto(("J2" if p.dos_jugadores else "TIGRE") + (": QUÍTALE SUS VIDAS" if p.dos_jugadores else ""), x0 + 215, 42, 40, c.CREMA)
        if p.mareo > 0:
            estado = "¡MAREADO! No puedes atacar"
        elif p.rugido_listo:
            estado = "RUGIDO LISTO: 3 carriles"
        elif p.garra > 0:
            estado = f"GARRA RÁPIDA {p.garra:.0f} s"
        else:
            estado = f"Fuerza: {p.voces} de 3 voces"
        self.texto(estado, x0 + 215, 95, 40, c.CREMA)
        # Tiempo
        apuro = p.tiempo < 15
        self.texto(str(math.ceil(p.tiempo)), c.ANCHO / 2, 52, 80, c.NARANJA if apuro and int(self.reloj * 4) % 2 else c.TINTA)
        self.texto("¡APÚRATE!" if apuro else "segundos", c.ANCHO / 2, 98, 30, c.TINTA)

    def voz(self, p):
        if p.voces == 0 or p.t >= p.voz_hasta:
            return
        lado = -1 if p.voces % 2 else 1
        x, y = c.ANCHO / 2 + lado * 480, c.SUELO + 10
        self.persona(x, y, 1.25, quien=NOMBRES_VOZ[p.voces - 1], grita=True)
        self.globo("¡UN TIGRE!", x, y - 330)
        if p.voces > 1:
            self.texto("¡EL TIGRE CRECE!", c.ANCHO / 2, 180, 80, c.NARANJA)

    def ella(self, p, x, y):
        sube = math.sin(math.pi * (1 - p.ella.salto / c.DURA_SALTO)) * 125 if p.ella.salto > 0 else 0
        pygame.draw.ellipse(self.lienzo, c.GRIS, (x - 40, y - 10, 80, 20))
        if p.invulnerable > 0 and int(self.reloj * 16) % 2:
            return y - 190 - sube
        if p.turbo > 0:
            for i in range(3):
                pygame.draw.line(self.lienzo, c.AZUL, (x - 45 + i * 45, y + 8), (x - 45 + i * 45, y + 60), 7)
        self.persona(x, y - sube, 1.0, (250, 248, 240), mochila=True, frente=False)
        if p.giro > 0 or p.aviso_no_voltees > 0:
            pygame.draw.circle(self.lienzo, c.PIEL, (x + 12, y - 152 - sube), 18)
        if p.escudo:
            pygame.draw.circle(self.lienzo, c.AZUL, (x, y - 85 - sube), 108, 6)
        return y - 200 - sube

    def carrera(self, p, dt):
        self.reloj += dt
        self.avance += dt * (p.velocidad() if p.estado == "carrera" else 12)
        fuerza = min(1.0, max(0.0, (p.t - 5) / 20))
        camino["curva"] = 0.11 * fuerza * math.sin(self.avance / 330)
        camino["subida"] = 0.035 * fuerza * math.sin(self.avance / 210)
        self.escenario(p.voces == 3)
        # El carril que el tigre esta por golpear se pinta de naranja
        if p.carga > 0 or p.golpe_visible > 0:
            capa = pygame.Surface((c.ANCHO, c.ALTO), pygame.SRCALPHA)
            for k in ((-1, 0, 1) if p.rugiendo else (p.tigre.carril,)):
                puntos = [proyectar(k + a, z)[:2] for a, z in ((-0.5, 5), (0.5, 5), (0.5, -12), (-0.5, -12))]
                pygame.draw.polygon(capa, (*c.NARANJA, 210 if p.golpe_visible > 0 else 110), puntos)
            self.lienzo.blit(capa, (0, 0))
        detras = [x for x in p.cosas if x.z <= 0]
        for cosa in sorted((x for x in p.cosas if x.z > 0), key=lambda x: -x.z):
            self.cosa(cosa)
        x, y, _ = proyectar(p.ella.x, 0)
        arriba = self.ella(p, x, y)
        for cosa in detras:
            self.cosa(cosa)
        if p.voces:
            self.dibujar_tigre(p)
        self.etiqueta("J1 CORRE", x, arriba - 20, c.AZUL)
        self.voz(p)
        self.marcador(p)
        if p.rugiendo and p.carga > 0:
            self.texto("¡J1, SALTA!", c.ANCHO / 2, 190, 80, c.AZUL)
        if p.aviso_no_voltees > 0:
            self.globo("¡NO VOLTEES! Faltan pruebas", c.ANCHO / 2, 190)
        if self.reloj < self.mensaje_hasta and p.pruebas < 3:
            self.texto(self.mensaje, c.ANCHO / 2, 250, 80, self.color_mensaje)
        if p.estado == "cartel":
            self.cartel(p)
        elif p.pruebas == 3:
            self.duelo(p)

    def dibujar_tigre(self, p):
        z = p.z_tigre() * (0.45 if p.golpe_visible > 0 else 1)
        x, y, e = proyectar(p.tigre.x, z)
        sube = math.sin(math.pi * (1 - p.tigre.salto / c.DURA_SALTO)) * 120 if p.tigre.salto > 0 else 0
        if p.mareo > 0:
            x += 12 * math.sin(self.reloj * 22)
        if p.rugiendo and (p.carga > 0 or p.golpe_visible > 0):     # ondas del rugido
            for i in range(3):
                radio = 60 + ((self.reloj * 420 + i * 130) % 390)
                pygame.draw.circle(self.lienzo, c.NARANJA, (x, y - 90), radio, 8)
        pygame.draw.ellipse(self.lienzo, c.GRIS, (x - 55, y - 10, 110, 22))
        cabeza = self.tigre(x, y - sube, e * 0.46, p.voces, p.carga > 0)
        if p.golpe_visible > 0 and not p.rugiendo:                  # rayas del zarpazo
            for s in (-1, 0, 1):
                pygame.draw.line(self.lienzo, c.NARANJA, (x + s * 42 + 28, c.SUELO - 170), (x + s * 42 - 28, c.SUELO + 10), 14)
        if p.mareo > 0:
            for i in range(4):
                a = self.reloj * 7 + i * math.pi / 2
                pygame.draw.circle(self.lienzo, c.AMARILLO, (x + 60 * math.cos(a), cabeza + 15 + 15 * math.sin(a)), 10)
        self.etiqueta("J2 TIGRE" if p.dos_jugadores else "TIGRE", x, min(y - sube - 60, c.ALTO - 75), c.NARANJA)
        if p.recarga > 0:
            pygame.draw.rect(self.lienzo, c.GRIS_CLARO, (x - 60, c.ALTO - 24, 120, 14), border_radius=7)
            lleno = 1 - p.recarga / max(p.recarga, p.recarga_total)
            pygame.draw.rect(self.lienzo, c.NARANJA, (x - 60, c.ALTO - 24, 120 * lleno, 14), border_radius=7)
        elif p.dos_jugadores and p.puede_atacar():
            self.texto("[S] RUGE" if p.rugido_listo else "[S] ATACA", x, c.ALTO - 18, 40, c.NARANJA)

    def cartel(self, p):
        """Todo se detiene un momento para explicar el duelo final."""
        velo = pygame.Surface((c.ANCHO, c.ALTO), pygame.SRCALPHA)
        velo.fill((*c.TINTA, 170))
        self.lienzo.blit(velo, (0, 0))
        self.texto("¡YA TIENE LAS 3 PRUEBAS!", c.ANCHO / 2, 170, 80, c.CREMA)
        mitades = [(c.ANCHO / 2 - 300 * p.dos_jugadores, c.AZUL, "JUGADOR 1", "Mantén ESPACIO", "para voltear y ganar")]
        if p.dos_jugadores:
            mitades.append((c.ANCHO / 2 + 300, c.NARANJA, "JUGADOR 2", "Atácala con S", "para que no voltee"))
        for x, color, quien, uno, dos in mitades:
            pygame.draw.rect(self.lienzo, color, (x - 270, 270, 540, 250), border_radius=24)
            self.texto(quien, x, 325, 54, c.CREMA)
            self.texto(uno, x, 400, 80, c.CREMA)
            self.texto(dos, x, 465, 54, c.CREMA)

    def duelo(self, p):
        caja = pygame.Rect(0, 0, 640, 80)
        caja.center = (c.ANCHO / 2, 185)
        pygame.draw.rect(self.lienzo, c.TINTA, caja, border_radius=24)
        if p.giro > 0:
            lleno = caja.copy()
            lleno.width = max(48, int(caja.width * p.giro / c.DURA_VOLTEAR))
            pygame.draw.rect(self.lienzo, c.VERDE, lleno, border_radius=24)
        self.texto("VOLTEANDO..." if p.giro > 0 else "J1: MANTÉN ESPACIO", c.ANCHO / 2, 186, 54, c.CREMA)

    # ---------- otras pantallas ----------

    def titulo(self, dos, record):
        self.lienzo.fill(c.CREMA)
        self.texto("NO VOLTEES", c.ANCHO / 2, 180, 170)
        for i, nombre in enumerate(("1 JUGADOR", "2 JUGADORES")):
            x, marcado = c.ANCHO / 2 + (-200, 200)[i], dos == bool(i)
            pygame.draw.rect(self.lienzo, c.TINTA, (x - 170, 340, 340, 90), 0 if marcado else 4, border_radius=18)
            self.texto(nombre, x, 385, 54, c.CREMA if marcado else c.TINTA)
        self.texto("Uno corre. El otro es el tigre." if dos else "Corres. La computadora es el tigre.", c.ANCHO / 2, 490, 54)
        self.tecla("<", c.ANCHO / 2 - 160, 590)
        self.tecla(">", c.ANCHO / 2 - 80, 590)
        self.tecla("ESPACIO", c.ANCHO / 2 + 90, 590)
        if record:
            self.texto(f"Récord del salón: {record:.1f} s", c.ANCHO / 2, 685, 30)

    def practica(self, dos, hechas, muestra, dt):
        """Cada persona prueba sus teclas y ve quien es antes de empezar."""
        self.reloj += dt
        self.lienzo.fill(c.CREMA)
        lados = [(320 if dos else 640, "JUGADOR 1: ERES ELLA", c.AZUL, "<>^", ("izquierda", "derecha", "salta"),
                  "Junta 3 pruebas y voltea", ("escudo", "cafe", "corazon"), ("1 golpe gratis", "corres sin daño", "+1 vida")),
                 (960, "JUGADOR 2: ERES EL TIGRE", c.NARANJA, "ADWS", ("izquierda", "derecha", "salta", "ataca"),
                  f"Quítale sus {c.VIDAS} vidas", ("garra", "megafono"), ("atacas más rápido", "atacas 3 carriles"))]
        for i, (x, quien, color, teclas, nombres, meta, poderes, hacen) in enumerate(lados[:2 if dos else 1]):
            self.texto(quien, x, 45, 54, color)
            self.texto(meta, x, 95, 54)
            px = x + muestra.carriles[i] * 110
            for k in (-1.5, -0.5, 0.5, 1.5):
                pygame.draw.line(self.lienzo, c.GRIS, (x + k * 110, 135), (x + k * 110, 350), 3)
            sube = math.sin(math.pi * muestra.saltos[i] / 0.5) * 50
            if i == 0:
                self.persona(px, 345 - sube, 1.0, (250, 248, 240), mochila=True, frente=False)
            else:
                self.tigre(px, 350 - sube, 0.6, 3, muestra.ataque > 0)
                if muestra.ataque > 0:
                    for s in (-1, 0, 1):
                        pygame.draw.line(self.lienzo, c.NARANJA, (px + s * 34 + 20, 150), (px + s * 34 - 20, 270), 12)
            for j, (letra, nombre) in enumerate(zip(teclas, nombres)):
                tx = x + (j - (len(teclas) - 1) / 2) * 115
                self.tecla(letra, tx, 400, True, c.VERDE if letra in hechas else color)
                self.texto(nombre, tx, 448, 30)
            for j, (poder, hace) in enumerate(zip(poderes, hacen)):
                tx = x + (j - (len(poderes) - 1) / 2) * 195
                self.premio(poder, tx, 560, 0.75)
                self.texto(hace, tx, 624, 30)
        self.texto("Prueben todas sus teclas para empezar" if dos else "Prueba tus teclas para empezar", c.ANCHO / 2, 685, 40, c.VERDE)

    def victoria(self, p, t, record):
        self.lienzo.fill(c.CREMA)
        if t < 1:
            return self.texto("...", c.ANCHO / 2, c.ALTO / 2, 80)
        self.gato(820, 440, 2.4, c.GRIS)
        self.gato(680, 560, 1.0, c.NARANJA)
        self.persona(400, 570, 1.5, (250, 248, 240), mochila=True, grita=True)
        azar = random.Random(4)
        for _ in range(70):
            x, v = azar.randrange(c.ANCHO), azar.uniform(90, 260)
            color = azar.choice((c.NARANJA, c.VERDE, c.TINTA))
            pygame.draw.rect(self.lienzo, color, (x + 20 * math.sin(t * 3 + x), (t - 1) * v % 900 - 100, 12, 18))
        self.texto("GANÓ JUGADOR 1" if p.dos_jugadores else "¡GANASTE!", 230, 60, 54, c.AZUL)
        if t > 2:
            self.texto("Jugador 2, eras un gatito." if p.dos_jugadores else "Era un gatito.", 800, 60, 80)
        if t > 3.5:
            puntos = [(1180, 250), (1180, 400), (1180, 550)]
            for i in range(min(3, int((t - 3.5) / 0.5) + 1)):
                origen = puntos[2 - i]
                destino = puntos[0] if i < 2 else (700, 500)
                pygame.draw.line(self.lienzo, c.NARANJA, (origen[0], origen[1] - 60), (destino[0], destino[1] - 60), 6)
            for quien, (x, y) in zip(NOMBRES_VOZ, puntos):
                self.persona(x, y, 0.6, quien=quien)
        if t > 5:
            self.texto("Tres voces. Una sola sombra.", c.ANCHO / 2, 640, 54)
            self.texto(f"{p.t:.1f} s   ·   récord {record:.1f} s   ·   ENTER: otra vez", c.ANCHO / 2, 690, 30)

    def derrota(self, p, t):
        self.lienzo.fill(c.GRIS)
        self.persona(430, 520, 1.5, (250, 248, 240), mochila=True, grita=True)
        self.persona(870, 520, 1.2, c.GRIS_CLARO, grita=t > 1.5)
        self.globo("¡UN TIGRE!", 480, 200)
        self.texto("GANÓ JUGADOR 2: EL TIGRE" if p.dos_jugadores else "TE ATRAPÓ EL MIEDO", c.ANCHO / 2, 70, 80, c.TINTA)
        self.texto("Ahora tú también lo gritas.", c.ANCHO / 2, 580, 54, c.CREMA)
        falta = 3 - p.pruebas
        self.texto("Se acabó el tiempo." if p.tiempo <= 0 else ("Tenías las pruebas. Te faltó voltear." if falta == 0 else "Te faltó 1 prueba" if falta == 1
                    else f"Te faltaron {falta} pruebas"), c.ANCHO / 2, 632, 40, c.CREMA)
        self.texto("ENTER: otra vez, cambien de lugar" if p.dos_jugadores else "ENTER: otra vez", c.ANCHO / 2, 685, 40, c.TINTA)

    def pausa(self):
        self.texto("PAUSA", c.ANCHO / 2, 300, 170)
        self.texto("ESC: seguir   ·   Q: salir al título", c.ANCHO / 2, 410, 40)

    def mostrar(self, dt):
        self.temblor = max(0.0, self.temblor - dt * 30)
        dx, dy = (random.uniform(-1, 1) * self.temblor for _ in range(2))
        self.pantalla.fill(c.TINTA)
        self.pantalla.blit(self.lienzo, (dx, dy))
