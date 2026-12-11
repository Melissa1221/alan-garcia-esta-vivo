"""Lo que se ve de los poderes: cajas sorpresa, iconos, caballo, billetes y baile. Todo con codigo."""

import math

import pygame

import config as c
from poderes import ALAN, TU

AMARILLO, MARRON, CRIN, MORADO = (255, 220, 40), (150, 92, 48), (60, 38, 26), (115, 35, 130)
BILLETE, BILLETE_OSCURO = (120, 190, 120), (50, 110, 60)
COLORES_CAJA = (c.ROJO, c.NARANJA, (235, 190, 30), c.VERDE, c.AZUL, (150, 70, 190))

NOMBRES_PODER = {
    "gaaa": "¡GAAA!", "combi": "LA COMBI", "llanta": "PONTE UNA LLANTA",
    "yape": "YAPEO", "bebito": "BEBITO FIU FIU", "novayan": "¡NO VAYAN!",
    "caballo": "CABALLO VIEJO", "patada": "LA PATADA", "imbeciles": "¡IMBÉCILES!",
    "plata": "LLEGA SOLA", "reggaeton": "REGGAETÓN", "tren": "TREN ELÉCTRICO",
}
# Lo que hace cada poder, para la lista de la pausa
EFECTOS_PODER = {
    "gaaa": "Borra los obstáculos de la vía", "combi": "Nada te golpea por 3 segundos",
    "llanta": "Le lanzas una llanta: si le pega, lo marea", "yape": "+1 vida (o escudo si estás completa)",
    "bebito": "Alan se pone a bailar y no ataca", "novayan": "Alan pierde el poder que tenía",
    "caballo": "Galopa y ataca más seguido", "patada": "Te patea un cono: ¡salta!",
    "imbeciles": "Su próximo tanque cae en los 3 carriles", "plata": "Billetes que te tapan la vista",
    "reggaeton": "Tus flechas van al revés", "tren": "Te manda un tren a tu carril",
}
RULETAS = {TU: tuple(NOMBRES_PODER)[:6], ALAN: tuple(NOMBRES_PODER)[6:]}
# Frase que sale arriba al usar cada poder
AVISOS_PODER = {
    "tu_gaaa": (c.AZUL, "¡GAAAAA! Tu grito limpia la vía"),
    "tu_combi": (c.AZUL, "¡SUBE, SUBE! En combi nada te golpea"),
    "tu_llanta": (c.AZUL, "¿Por qué no te pones una LLANTA? ¡Va para Alan!"),
    "tu_yape": (c.AZUL, "¡TE YAPEARON! +1 vida, o escudo si estás completo"),
    "tu_bebito": (c.AZUL, "BEBITO FIU FIU: Alan se pone a bailar"),
    "tu_novayan": (c.AZUL, "«¡NO VAYAN!»: Alan duda y pierde su poder"),
    "alan_caballo": (c.NARANJA, "Alan usa CABALLO VIEJO: galopa y ataca más seguido"),
    "alan_patada": (c.NARANJA, "Alan usa LA PATADA: ¡salta el cono!"),
    "alan_imbeciles": (c.NARANJA, "Alan grita «¡IMBÉCILES!»: lluvia de tanques"),
    "alan_plata": (c.NARANJA, "LA PLATA LLEGA SOLA: ¡te tapan los billetes!"),
    "alan_reggaeton": (c.NARANJA, "REGGAETÓN: ¡tus flechas están AL REVÉS!"),
    "alan_tren": (c.NARANJA, "Alan manda un TREN a tu carril: ¡muévete!"),
}


class DibujoPoderes:
    """Se mezcla con Dibujo: usa su lienzo, sus imagenes y su reloj."""

    def caja_sorpresa(self, x, y, e):
        """Cubo con «?» que flota y cambia de color."""
        lado = 92 * e
        cy = y - 80 * e + 10 * e * math.sin(self.reloj * 4)
        color = COLORES_CAJA[int(self.reloj * 6) % len(COLORES_CAJA)]
        claro = tuple(min(255, v + 60) for v in color)
        oscuro = tuple(int(v * 0.65) for v in color)
        hondo = lado * 0.22
        izq, arriba = x - lado / 2, cy - lado / 2
        pygame.draw.ellipse(self.lienzo, (90, 85, 80), (x - lado * 0.5, y - 9 * e, lado, 18 * e))
        pygame.draw.polygon(self.lienzo, claro, [(izq, arriba), (izq + hondo, arriba - hondo),
                                                 (izq + lado + hondo, arriba - hondo), (izq + lado, arriba)])
        pygame.draw.polygon(self.lienzo, oscuro, [(izq + lado, arriba), (izq + lado + hondo, arriba - hondo),
                                                  (izq + lado + hondo, arriba + lado - hondo), (izq + lado, arriba + lado)])
        pygame.draw.rect(self.lienzo, color, (izq, arriba, lado, lado))
        pygame.draw.rect(self.lienzo, c.BLANCO, (izq, arriba, lado, lado), max(1, int(5 * e)))
        tam = max((t for t in self.fuentes if t <= lado * 0.9), default=None)
        if tam:
            self.texto("?", x, cy, tam)

    def icono_poder(self, poder, x, y, e):
        """Icono de unos 80 px de lado con e = 1."""
        def pts(*puntos):
            return [(x + a * e, y + b * e) for a, b in puntos]

        if poder == "gaaa":             # boca abierta con su grito
            pygame.draw.circle(self.lienzo, AMARILLO, (x, y - 4 * e), 34 * e)
            pygame.draw.ellipse(self.lienzo, c.NEGRO, (x - 17 * e, y - 8 * e, 34 * e, 32 * e))
            for lado in (-1, 1):
                pygame.draw.line(self.lienzo, c.NEGRO, (x + lado * 20 * e, y - 24 * e), (x + lado * 8 * e, y - 16 * e), max(2, int(5 * e)))
            self.texto("GAAA", x, y + 30 * e, 22, c.ROJO)
        elif poder == "combi":
            self.combi(x, y + 34 * e, 0.42 * e)
        elif poder == "llanta":
            self.llanta(x, y, 36 * e, 0)
        elif poder == "yape":           # celular con el monto
            pygame.draw.rect(self.lienzo, c.NEGRO, (x - 24 * e, y - 38 * e, 48 * e, 76 * e), border_radius=int(9 * e))
            pygame.draw.rect(self.lienzo, MORADO, (x - 19 * e, y - 31 * e, 38 * e, 62 * e))
            self.texto("S/1", x, y, 22, c.BLANCO, borde=False)
        elif poder == "bebito":
            self.corazon(x, y - 6 * e, 1.5 * e, (255, 120, 170))
            self.nota(x + 4 * e, y, 0.8 * e, c.BLANCO)
        elif poder == "novayan":        # señal de prohibido
            pygame.draw.circle(self.lienzo, c.BLANCO, (x, y), 36 * e)
            pygame.draw.circle(self.lienzo, c.ROJO, (x, y), 36 * e, max(3, int(9 * e)))
            self.texto("NO", x, y + 1, 36 if e > 0.6 else 22, c.ROJO, borde=False)
        elif poder == "caballo":        # cabeza de perfil
            pygame.draw.polygon(self.lienzo, CRIN, pts((4, -38), (26, -24), (36, 34), (20, 34)))
            pygame.draw.polygon(self.lienzo, MARRON, pts((-4, -26), (4, -40), (10, -26), (22, -8), (28, 34), (-8, 34),
                                                         (-4, 8), (-24, 16), (-36, 8), (-32, -6)))
            pygame.draw.circle(self.lienzo, c.NEGRO, (x - 8 * e, y - 12 * e), 4 * e)
            pygame.draw.circle(self.lienzo, c.NEGRO, (x - 30 * e, y + 4 * e), 3 * e)
        elif poder == "patada":         # zapato y lineas de golpe
            pygame.draw.polygon(self.lienzo, (30, 45, 100), pts((-34, -36), (-10, -38), (-4, 4), (-28, 8)))
            pygame.draw.polygon(self.lienzo, c.NEGRO, pts((-30, 6), (-4, 2), (10, 12), (26, 14), (28, 28), (-28, 28)))
            for a, b in ((-14, -20), (0, -2), (14, 16)):
                pygame.draw.line(self.lienzo, c.NARANJA, *pts((20 - a / 3, a - 2), (36, b - 12)), max(2, int(5 * e)))
        elif poder == "imbeciles":      # boca gritando
            pygame.draw.ellipse(self.lienzo, c.ROJO, (x - 34 * e, y - 26 * e, 68 * e, 54 * e))
            pygame.draw.ellipse(self.lienzo, c.NEGRO, (x - 25 * e, y - 17 * e, 50 * e, 37 * e))
            pygame.draw.rect(self.lienzo, c.BLANCO, (x - 16 * e, y - 16 * e, 32 * e, 9 * e))
            pygame.draw.ellipse(self.lienzo, (240, 120, 140), (x - 14 * e, y + 5 * e, 28 * e, 14 * e))
        elif poder == "plata":
            for a, b in ((-8, -12), (0, 0), (8, 12)):
                caja = pygame.Rect(0, 0, 60 * e, 32 * e)
                caja.center = (x + a * e, y + b * e)
                pygame.draw.rect(self.lienzo, BILLETE, caja)
                pygame.draw.rect(self.lienzo, BILLETE_OSCURO, caja, max(1, int(3 * e)))
            pygame.draw.circle(self.lienzo, BILLETE_OSCURO, (x + 8 * e, y + 12 * e), 9 * e)
        elif poder == "reggaeton":      # estrella con nota musical
            estrella = [((38 if i % 2 == 0 else 17) * math.sin(i * math.pi / 5),
                         -(38 if i % 2 == 0 else 17) * math.cos(i * math.pi / 5)) for i in range(10)]
            pygame.draw.polygon(self.lienzo, c.ROJO, pts(*estrella))
            self.nota(x, y + 2 * e, 0.7 * e, c.BLANCO)
        else:
            img = self.img.get("tren_verde", 70 * e)
            self.lienzo.blit(img, img.get_rect(center=(x, y)))

    def llanta(self, x, y, radio, giro):
        """Llanta de frente con su aro; giro en radianes."""
        pygame.draw.circle(self.lienzo, c.NEGRO, (x, y), radio)
        pygame.draw.circle(self.lienzo, (75, 75, 82), (x, y), radio * 0.9, max(1, int(radio * 0.1)))
        pygame.draw.circle(self.lienzo, (205, 208, 215), (x, y), radio * 0.55)
        for i in range(5):
            a = giro + i * 2 * math.pi / 5
            pygame.draw.circle(self.lienzo, (90, 90, 98), (x + radio * 0.33 * math.cos(a), y + radio * 0.33 * math.sin(a)), radio * 0.09)

    def combi(self, x, pies, e):
        """Combi vista desde atras. Devuelve el alto del techo, donde va el pasajero."""
        brinco = 5 * e * abs(math.sin(self.reloj * 22))
        y = pies - brinco

        def caja(cx, arriba, ancho, alto, color, radio=0):
            pygame.draw.rect(self.lienzo, color, (x + (cx - ancho / 2) * e, y - arriba * e, ancho * e, alto * e), border_radius=int(radio * e))

        for lado in (-1, 1):
            caja(lado * 62, 26, 30, 30, c.NEGRO, 5)                  # llantas
        caja(0, 168, 184, 150, c.BLANCO, 18)                         # carroceria
        caja(0, 80, 184, 26, c.ROJO)                                 # franjas
        caja(0, 54, 184, 10, AMARILLO)
        caja(0, 152, 150, 58, (45, 60, 85), 8)                       # luna
        caja(0, 46, 70, 22, AMARILLO, 3)                             # placa
        for lado in (-1, 1):
            caja(lado * 78, 50, 18, 22, c.ROJO if int(self.reloj * 8) % 2 else (150, 20, 30), 4)
        if e > 0.7:
            self.texto("BAYÓVAR", x, y - 123 * e, 28, AMARILLO)
            self.texto("TODO SJL", x, y - 67 * e, 22)
        return 166 * e + brinco

    def nota(self, x, y, e, color):
        pygame.draw.ellipse(self.lienzo, color, (x - 14 * e, y + 6 * e, 18 * e, 13 * e))
        pygame.draw.line(self.lienzo, color, (x + 2 * e, y + 12 * e), (x + 2 * e, y - 20 * e), max(2, int(4 * e)))
        pygame.draw.line(self.lienzo, color, (x + 2 * e, y - 20 * e), (x + 14 * e, y - 12 * e), max(2, int(5 * e)))

    def notas(self, x, y, e):
        """Notas que suben alrededor de quien baila."""
        for i in range(4):
            k = (self.reloj * 0.9 + i / 4) % 1
            self.nota(x + 90 * e * math.sin(i * 2.4 + self.reloj * 2), y - 130 * e * k, 1.3 * e,
                      COLORES_CAJA[i + (i > 1)])

    def caballo(self, x, pies, e):
        """Caballo visto desde atras, en bloques como los demas personajes. Devuelve cuanto sube al jinete."""
        fase = self.reloj * 16
        salto = 8 * e * abs(math.sin(fase / 2))
        y = pies - salto

        def bloque(cx, arriba, ancho, alto, color):
            caja = pygame.Rect(0, 0, ancho * e, alto * e)
            caja.midtop = (x + cx * e, y - arriba * e)
            pygame.draw.rect(self.lienzo, color, caja)
            pygame.draw.rect(self.lienzo, tuple(int(v * 0.6) for v in color), caja, max(1, int(3 * e)))

        for lado in (-1, 1):                                # patas: se recogen alternadas
            recoge = 22 * max(0.0, math.sin(fase + (lado > 0) * math.pi))
            bloque(lado * 34, 70, 24, 70 - recoge, MARRON)
            bloque(lado * 34, 12 + recoge, 26, 14, CRIN)
        bloque(0, 158, 34, 60, CRIN)                        # cuello y orejas asoman adelante
        bloque(0, 138, 104, 84, MARRON)                     # anca
        bloque(9 * math.sin(fase / 2), 126, 22, 82, CRIN)   # cola
        return 92 * e + salto

    def llantas(self, p, proyectar):
        for llanta in p.llantas:
            x, y, e = proyectar(llanta.carril, llanta.z)
            self.llanta(x, y - 55 * e, 55 * e, self.reloj * 18)

    def hay_que_saltar(self, p):
        """El cono de Alan viene por tu carril y este es el momento de saltarlo."""
        return any(x.tipo == "pateado" and x.carril == p.ella.carril and 0 < x.z < x.rapidez * 0.45 for x in p.cosas)

    def onda_gaaa(self, p, x, y):
        """El grito sale de ti en anillos."""
        t = c.AVISO_PREMIO - p.aviso_premio
        if p.ultimo_premio != "tu_gaaa" or p.aviso_premio <= 0 or t > 0.8:
            return
        for i in range(4):
            radio = (t - i * 0.09) * 1300
            if radio > 10:
                pygame.draw.circle(self.lienzo, (AMARILLO, c.BLANCO)[i % 2], (x, y + 40), radio, max(2, int(16 * (1 - t / 0.8))))
        self.texto("¡GAAAAA!", c.ANCHO / 2, 300, 130, AMARILLO)

    def lluvia_billetes(self, p):
        """La plata llega sola: billetes que caen y tapan la vista, pero dejan ver por los huecos."""
        if p.billetes <= 0:
            return
        if not hasattr(self, "billete"):
            self.billete = pygame.Surface((190, 96), pygame.SRCALPHA)
            self.billete.fill(BILLETE)
            pygame.draw.rect(self.billete, BILLETE_OSCURO, self.billete.get_rect().inflate(-10, -10), 4)
            pygame.draw.circle(self.billete, BILLETE_OSCURO, (95, 48), 30, 4)
            signo = self.fuentes[36].render("S/", True, BILLETE_OSCURO)
            self.billete.blit(signo, signo.get_rect(center=(95, 49)))
        pasado = c.DURA_BILLETES - p.billetes
        for i in range(26):
            y = -150 - (i * 83) % 620 + pasado * (430 + (i * 37) % 160)
            x = (i * 211) % c.ANCHO + 40 * math.sin(self.reloj * 3 + i)
            img = pygame.transform.rotate(self.billete, 35 * math.sin(self.reloj * 2.5 + i * 1.7))
            self.lienzo.blit(img, img.get_rect(center=(x, y)))

    def ranura(self, mano, opciones, x, y, color, pista):
        """Cuadro con el poder guardado. (x, y) es su centro."""
        caja = pygame.Rect(0, 0, 92, 92)
        caja.center = (x, y)
        self.panel(caja, alfa=210)
        listo = mano.lista()
        pygame.draw.rect(self.lienzo, color if listo else (120, 115, 130), caja, 5, border_radius=4)
        if mano.poder is None:
            return
        poder = mano.poder
        if not listo:                           # la ruleta pasa por todos antes de parar
            poder = opciones[int(self.reloj * 14) % len(opciones)]
        self.icono_poder(poder, x, y, 0.9)
        if listo:
            nombre = NOMBRES_PODER[poder]
            medio = self.fuentes[22].size(nombre)[0] / 2 + 8
            self.texto(nombre, max(medio, min(c.ANCHO - medio, x)), y + 62, 22, color if color != c.AZUL else AMARILLO)
            if pista and int(self.reloj * 4) % 4:
                self.etiqueta_simple(pista, x + 125, y, color)

    def lista_poderes(self):
        """En la pausa: los 12 poderes con su icono y lo que hacen, tuyos a la izquierda y de Alan a la derecha."""
        for quien, x, color, titulo in ((TU, 70, c.AZUL, "TUS PODERES · ESPACIO"), (ALAN, 680, c.NARANJA, "LOS DE ALAN")):
            self.texto(titulo, x + 265, 165, 36, color)
            for i, poder in enumerate(RULETAS[quien]):
                y = 230 + i * 66
                self.caja(pygame.Rect(x, y - 28, 56, 56), (30, 28, 40), color, 3)
                self.icono_poder(poder, x + 28, y, 0.6)
                self.texto(NOMBRES_PODER[poder], x + 72, y - 12, 28, color, izquierda=True)
                self.texto(EFECTOS_PODER[poder], x + 72, y + 15, 22, izquierda=True)

    def marcador_poderes(self, p):
        if p.t < c.PRIMERA_CAJA - 1:
            return
        self.ranura(p.manos[TU], RULETAS[TU], 66, 142, c.AZUL, "ESPACIO")
        self.ranura(p.manos[ALAN], RULETAS[ALAN], c.ANCHO - 66, 142, c.NARANJA, "")
        if p.baile > 0:
            self.texto("<<  FLECHAS AL REVÉS  >>", c.ANCHO / 2, c.ALTO - 34, 48, c.NARANJA)
