"""Todo lo que se ve. Las reglas viven en partida.py; aqui solo se dibuja su estado.

Las figuras (arte/sprites) se generaron con IA en estilo voxel y se recortaron con
nuestro propio filtro (quitar el fondo verde). La pista, la perspectiva y las
animaciones se calculan aqui con codigo.
"""

import math
import random
from pathlib import Path

import pygame

import config as c
from historia import ESCENAS

SPRITES = Path(__file__).parent / "arte" / "sprites"

# La pista de piedra de la Muralla, con sus almenas
PIEDRA, PIEDRA_OSCURA, PIEDRA_CLARA, JUNTA = (200, 194, 182), (140, 133, 124), (228, 222, 210), (172, 165, 152)

# Altura en pixeles de cada obstaculo cuando esta pegado a la corredora (z = 0)
ALTO_COSA = {"jarron": 135, "sacos": 120, "barricada": 125, "caseta": 320}
COLOR_NOMBRE = {"TU": c.AZUL, "TIGRE": c.NARANJA, "REY": (200, 150, 20), "MINISTRO": (160, 30, 40)}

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


class Imagenes:
    """Carga cada PNG una vez y guarda sus versiones escaladas para no recalcularlas."""

    def __init__(self):
        self.originales = {f.stem: pygame.image.load(str(f)).convert_alpha() for f in SPRITES.glob("*.png")}
        self.cache = {}

    def get(self, nombre, alto, espejo=False):
        alto = max(4, int(alto) // 4 * 4)          # de 4 en 4 pixeles: menos versiones en memoria
        clave = (nombre, alto, espejo)
        if clave not in self.cache:
            img = self.originales[nombre]
            ancho = max(1, round(img.get_width() * alto / img.get_height()))
            img = pygame.transform.smoothscale(img, (ancho, alto))
            self.cache[clave] = pygame.transform.flip(img, True, False) if espejo else img
        return self.cache[clave]

    def cubrir(self, nombre):
        """El fondo escalado para cubrir toda la pantalla."""
        img = self.originales[nombre]
        escala = max(c.ANCHO / img.get_width(), c.ALTO / img.get_height())
        return pygame.transform.smoothscale(img, (round(img.get_width() * escala), round(img.get_height() * escala)))


class Dibujo:
    def __init__(self, pantalla):
        self.personaje = "chica"
        self.pantalla = pantalla
        self.lienzo = pygame.Surface((c.ANCHO, c.ALTO))
        self.img = Imagenes()
        self.fondo, self.inicio = self.img.cubrir("fondo"), self.img.cubrir("inicio")
        self.antiguo = self.fondo.copy()                     # la misma Muralla, en sepia: el pasado
        sepia = pygame.Surface(self.antiguo.get_size(), pygame.SRCALPHA)
        sepia.fill((150, 100, 40, 140))
        self.antiguo.blit(sepia, (0, 0))
        nombre = pygame.font.match_font("arialroundedmtbold,arialrounded,verdana,arial")
        self.fuentes = {t: pygame.font.Font(nombre, t) for t in (22, 28, 36, 48, 64, 96, 130)}
        self.temblor = self.avance = self.reloj = 0.0
        self.mensaje, self.mensaje_hasta, self.color_mensaje = "", 0.0, c.BLANCO

    # ---------- piezas basicas ----------

    def texto(self, texto, x, y, tam=36, color=c.BLANCO, borde=True):
        """Texto centrado con borde oscuro, para que se lea sobre cualquier fondo."""
        fuente = self.fuentes[tam]
        if borde:
            sombra = fuente.render(texto, True, c.NEGRO)
            g = max(2, tam // 14)
            for dx, dy in ((-g, 0), (g, 0), (0, -g), (0, g), (-g, -g), (g, g), (-g, g), (g, -g)):
                self.lienzo.blit(sombra, sombra.get_rect(center=(x + dx, y + dy)))
        imagen = fuente.render(texto, True, color)
        self.lienzo.blit(imagen, imagen.get_rect(center=(x, y)))

    def parrafo(self, texto, x, y, ancho, tam, color):
        """Texto alineado a la izquierda que salta de linea si no cabe."""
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
        """Dibuja una figura con los pies en (x, pies). Devuelve la y de su cabeza."""
        img = self.img.get(nombre, alto, espejo)
        if alfa < 255:
            img = img.copy()
            img.set_alpha(alfa)
        self.lienzo.blit(img, img.get_rect(midbottom=(x, pies)))
        return pies - img.get_height()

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
        """Nombres de las figuras del personaje elegido."""
        if self.personaje == "chica":
            return {"corre": ("chica_corre", "chica_corre"), "salta": "chica_salta", "frente": "chica_frente"}
        return {"corre": ("chico_corre", "chico_corre2"), "salta": "chico_salta", "frente": "chico_frente"}

    def poner_fondo(self, fondo):
        self.lienzo.blit(fondo, ((c.ANCHO - fondo.get_width()) / 2, c.ALTO - fondo.get_height()))

    def velo(self, color, alfa):
        capa = pygame.Surface((c.ANCHO, c.ALTO), pygame.SRCALPHA)
        capa.fill((*color, alfa))
        self.lienzo.blit(capa, (0, 0))

    # ---------- la carrera ----------

    def escenario(self, p):
        mover = camino["curva"] * 300
        self.lienzo.blit(self.fondo, ((c.ANCHO - self.fondo.get_width()) / 2 - mover, c.ALTO - self.fondo.get_height()))
        tramos = [-12, -6, 0, 4, 9, 15, 23, 33, 46, 62, 82, 106, 135, 170]
        borde = lambda k: [proyectar(k, z)[:2] for z in tramos]
        pygame.draw.polygon(self.lienzo, PIEDRA, borde(-1.6) + borde(1.6)[::-1])
        for i in range(30):                                     # juntas de las losas
            z = (i * 6 - self.avance) % 180 - 12
            pygame.draw.line(self.lienzo, JUNTA, proyectar(-1.6, z)[:2], proyectar(1.6, z)[:2], 3)
        for k in (-0.5, 0.5):
            pygame.draw.lines(self.lienzo, JUNTA, False, borde(k), 3)
        if p.progreso() > 0.82:
            self.torre(p)
        for lado in (-1, 1):
            self.almenas(lado, borde)

    def almenas(self, lado, borde):
        """El muro a cada lado de la pista, con bloques que pasan (se ven como cubos)."""
        dentro, fuera = lado * 1.6, lado * 2.1
        pygame.draw.polygon(self.lienzo, PIEDRA_OSCURA, borde(dentro) + borde(fuera)[::-1])
        for z in sorted(((i * 5 - self.avance) % 175 - 10 for i in range(35)), reverse=True):
            x1, y1, e = proyectar(dentro, z)
            x2, _, _ = proyectar(fuera, z)
            alto, tapa = 75 * e, 9 * e
            frente = [(x1, y1), (x2, y1), (x2, y1 - alto), (x1, y1 - alto)]
            arriba = [(x1, y1 - alto), (x2, y1 - alto), (x2, y1 - alto - tapa), (x1, y1 - alto - tapa)]
            pygame.draw.polygon(self.lienzo, PIEDRA, frente)
            pygame.draw.polygon(self.lienzo, PIEDRA_CLARA, arriba)
            pygame.draw.polygon(self.lienzo, PIEDRA_OSCURA, frente, max(1, int(3 * e)))

    def torre(self, p):
        """Al final del camino se acerca la torre (la meta)."""
        falta = (1 - p.progreso()) / 0.18                       # 1 = recien aparece, 0 = llego
        x, y, e = proyectar(0, 16 + falta * 90)
        self.sprite("caseta", x, y, 900 * e)

    def cosa(self, cosa):
        x, y, e = proyectar(cosa.carril, cosa.z)
        if cosa.z < -2:
            return
        pygame.draw.ellipse(self.lienzo, (90, 85, 80), (x - 70 * e, y - 12 * e, 140 * e, 24 * e))
        self.sprite(cosa.tipo, x, y + 6 * e, ALTO_COSA[cosa.tipo] * e)

    def ella(self, p, x, y):
        figuras = self.quien()
        sube = math.sin(math.pi * (1 - p.ella.salto / c.DURA_SALTO)) * 130 if p.ella.salto > 0 else 0
        pygame.draw.ellipse(self.lienzo, (90, 85, 80), (x - 45, y - 10, 90, 20))
        if p.invulnerable > 0 and int(self.reloj * 16) % 2:      # parpadea tras un golpe
            return y - 230 - sube
        if p.giro > 0 or p.aviso_no_voltees > 0:
            nombre, espejo = figuras["frente"], False
        elif p.ella.salto > 0:
            nombre, espejo = figuras["salta"], False
        else:
            paso = int(self.reloj * 8) % 2                      # dos pasos que se alternan
            nombre = figuras["corre"][paso]
            espejo = paso == 1 and figuras["corre"][0] == figuras["corre"][1]
        return self.sprite(nombre, x, y - sube + 8, 230, espejo)

    def dibujar_tigre(self, p):
        """El tigre corre detras. Mientras menos vidas tiene ella, mas grande (cerca) se ve."""
        cerca = 1 - p.vidas / c.VIDAS
        x = proyectar(p.tigre.x, 0)[0]
        x = c.ANCHO / 2 + (x - c.ANCHO / 2) * 1.25
        pies = c.ALTO + 60 - 30 * cerca
        alto = 190 + 120 * cerca
        sube = math.sin(math.pi * (1 - p.tigre.salto / c.DURA_SALTO)) * 110 if p.tigre.salto > 0 else 0
        if p.mareo > 0:
            x += 10 * math.sin(self.reloj * 22)
            pies += 40 * min(1.0, p.mareo * 2)
        if p.golpe_visible > 0:
            nombre, pies, alto = "tigre_lanza", pies - 170, alto * 1.15
        elif p.carga > 0:
            nombre, alto = "tigre_lanza", alto * 1.05
        elif p.tigre.salto > 0:
            nombre = "tigre_salta"
        else:
            nombre = ("tigre_corre", "tigre_corre2")[int(self.reloj * 8) % 2]
        arriba = self.sprite(nombre, x, pies - sube, alto)
        if p.mareo > 0:                                         # estrellitas de mareo
            for i in range(4):
                a = self.reloj * 7 + i * math.pi / 2
                pygame.draw.circle(self.lienzo, (255, 220, 40), (x + 70 * math.cos(a), arriba + 15 + 18 * math.sin(a)), 11)
        self.etiqueta("J2 TIGRE" if p.dos_jugadores else "TIGRE", x, max(arriba - 25, c.SUELO - 40), c.NARANJA)

    def carril_en_peligro(self, p):
        """El carril donde el tigre va a caer se pinta de naranja: es el aviso para esquivar."""
        if p.carga <= 0 and p.golpe_visible <= 0:
            return
        capa = pygame.Surface((c.ANCHO, c.ALTO), pygame.SRCALPHA)
        k = p.tigre.carril
        puntos = [proyectar(k + a, z)[:2] for a, z in ((-0.5, 6), (0.5, 6), (0.5, -12), (-0.5, -12))]
        pygame.draw.polygon(capa, (*c.NARANJA, 200 if p.golpe_visible > 0 else 110), puntos)
        self.lienzo.blit(capa, (0, 0))

    def carrera(self, p, dt):
        self.reloj += dt
        if p.estado in ("intro", "carrera"):
            self.avance += dt * p.velocidad()
        fuerza = min(1.0, max(0.0, (p.t - 4) / 15))
        camino["curva"] = 0.1 * fuerza * math.sin(self.avance / 330)
        camino["subida"] = 0.03 * fuerza * math.sin(self.avance / 210)
        self.escenario(p)
        self.carril_en_peligro(p)
        detras = [x for x in p.cosas if x.z <= 0]
        for cosa in sorted((x for x in p.cosas if x.z > 0), key=lambda x: -x.z):
            self.cosa(cosa)
        x, y, _ = proyectar(p.ella.x, 0)
        arriba = self.ella(p, x, y)
        for cosa in detras:
            self.cosa(cosa)
        self.dibujar_tigre(p)
        self.etiqueta("J1 TÚ" if p.dos_jugadores else "TÚ", x, arriba - 15, c.AZUL)
        self.marcador(p)
        if p.estado == "intro":
            self.texto("¡CORRE!", c.ANCHO / 2, 250, 130, (255, 220, 40))
        if p.aviso_no_voltees > 0 and p.estado == "carrera":
            self.texto("¡NO VOLTEES! Primero llega a la torre", c.ANCHO / 2, 250, 48, c.ROJO)
        if self.reloj < self.mensaje_hasta:
            self.texto(self.mensaje, c.ANCHO / 2, 200, 64, self.color_mensaje)
        if p.estado == "cartel":
            self.cartel(p)
        elif p.estado == "duelo":
            self.duelo(p)

    def marcador(self, p):
        # Jugador 1: sus vidas
        self.panel(pygame.Rect(16, 14, 360, 70))
        self.texto("J1", 50, 49, 36, c.AZUL)
        for i in range(c.VIDAS):
            self.corazon(105 + i * 55, 47, 0.95, c.ROJO if p.vidas > i else (70, 65, 80))
        # Cuanto falta para la torre
        barra = pygame.Rect(c.ANCHO / 2 - 230, 32, 460, 26)
        self.panel(barra.inflate(24, 44))
        pygame.draw.rect(self.lienzo, (70, 65, 80), barra, border_radius=13)
        lleno = barra.copy()
        lleno.width = max(26, int(barra.width * p.progreso()))
        pygame.draw.rect(self.lienzo, c.VERDE, lleno, border_radius=13)
        self.texto("TORRE", barra.right - 2, barra.bottom + 16, 22)
        pygame.draw.circle(self.lienzo, c.AZUL, (lleno.right - 13, barra.centery), 15)
        pygame.draw.circle(self.lienzo, c.BLANCO, (lleno.right - 13, barra.centery), 15, 3)
        # Jugador 2: si puede lanzarse
        self.panel(pygame.Rect(c.ANCHO - 316, 14, 300, 70))
        if p.mareo > 0:
            estado, color = "¡MAREADO!", (255, 220, 40)
        elif p.puede_atacar():
            estado, color = ("[S] LÁNZATE" if p.dos_jugadores else "LISTO"), c.NARANJA
        else:
            estado, color = "preparando...", (200, 190, 200)
            fraccion = 1 - p.recarga / max(p.recarga, p.recarga_total, 0.01)
            pygame.draw.rect(self.lienzo, c.NARANJA, (c.ANCHO - 300, 70, 268 * fraccion, 8), border_radius=4)
        self.texto("J2" if p.dos_jugadores else "CPU", c.ANCHO - 280, 45, 28, c.NARANJA)
        self.texto(estado, c.ANCHO - 150, 45, 28, color)

    def cartel(self, p):
        """Todo se detiene un momento para explicar el final."""
        self.velo((10, 10, 20), 170)
        self.texto("¡LLEGASTE A LA TORRE!", c.ANCHO / 2, 170, 64, (255, 220, 40))
        mitades = [(c.ANCHO / 2 - 300 * p.dos_jugadores, c.AZUL, "JUGADOR 1", "Mantén ESPACIO", "para voltear")]
        if p.dos_jugadores:
            mitades.append((c.ANCHO / 2 + 300, c.NARANJA, "JUGADOR 2", "Lánzate con S", "para impedirlo"))
        for x, color, nombre, uno, dos in mitades:
            caja = pygame.Rect(0, 0, 520, 230)
            caja.center = (x, 380)
            pygame.draw.rect(self.lienzo, color, caja, border_radius=24)
            pygame.draw.rect(self.lienzo, c.BLANCO, caja, 5, border_radius=24)
            self.texto(nombre, x, 310, 36)
            self.texto(uno, x, 380, 64)
            self.texto(dos, x, 445, 36)

    def duelo(self, p):
        caja = pygame.Rect(0, 0, 640, 76)
        caja.center = (c.ANCHO / 2, 180)
        pygame.draw.rect(self.lienzo, c.NEGRO, caja, border_radius=24)
        if p.giro > 0:
            lleno = caja.copy()
            lleno.width = max(48, int(caja.width * p.giro / c.DURA_VOLTEAR))
            pygame.draw.rect(self.lienzo, c.VERDE, lleno, border_radius=24)
        self.texto("VOLTEANDO..." if p.giro > 0 else "J1: MANTÉN ESPACIO", c.ANCHO / 2, 181, 48)
        self.texto(f"{math.ceil(max(0.0, p.tiempo_duelo))} s", c.ANCHO / 2, 245, 36, (255, 220, 40))

    # ---------- otras pantallas ----------

    def titulo(self, dos, record):
        self.reloj += 1 / c.FPS
        self.lienzo.blit(self.inicio, ((c.ANCHO - self.inicio.get_width()) / 2, (c.ALTO - self.inicio.get_height()) / 2))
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
        """Una escena de la historia con su caja de dialogo, como en una novela visual."""
        self.reloj += 1 / c.FPS
        escena = ESCENAS[n_escena]
        self.poner_fondo(self.antiguo if escena["fondo"] == "antiguo" else self.fondo)
        if escena["sombra"]:                                    # la sombra del tigre crece escena tras escena
            latido = 1 + 0.03 * math.sin(self.reloj * 3)
            self.sprite("sombra", 640, 560, escena["sombra"] * latido, alfa=170)
        quien_habla = escena["lineas"][n_linea][0]
        for nombre, x, alto in escena["personajes"]:
            figura = self.quien()["frente"] if nombre == "TU" else nombre
            habla = (nombre == "TU" and quien_habla == "TU") or (nombre != "TU" and quien_habla
                                                                  and nombre[:4].upper() in quien_habla.replace("Í", "I"))
            salto = 10 * abs(math.sin(self.reloj * 10)) if habla else 0
            self.sprite(figura, x, 560 - salto, alto)
        if escena.get("controles"):
            for i, t in enumerate(("<", ">", "^")):
                self.tecla(t, 310 + i * 70, 200, c.AZUL)
            if dos:
                for i, t in enumerate("ADWS"):
                    self.tecla(t, 795 + i * 70, 200, c.NARANJA)
        # Caja de dialogo
        caja = pygame.Rect(40, 560, c.ANCHO - 80, 145)
        pygame.draw.rect(self.lienzo, (250, 248, 240), caja, border_radius=22)
        pygame.draw.rect(self.lienzo, c.NEGRO, caja, 5, border_radius=22)
        texto = escena["lineas"][n_linea][1]
        if quien_habla == "TIGRE" and not dos:
            texto = "En este modo, la computadora es el tigre. ¡Corre y no te dejes alcanzar!"
        if quien_habla:
            nombre = "TÚ" if quien_habla == "TU" else quien_habla
            ancho = self.fuentes[28].size(nombre)[0] + 34
            etiqueta = pygame.Rect(70, 538, ancho, 44)
            pygame.draw.rect(self.lienzo, COLOR_NOMBRE.get(quien_habla, c.ROJO), etiqueta, border_radius=14)
            self.texto(nombre, etiqueta.centerx, etiqueta.centery + 1, 28, c.BLANCO, borde=False)
        self.parrafo(texto[:letras], 80, 598, c.ANCHO - 230, 36, c.NEGRO)
        if letras >= len(texto) and int(self.reloj * 3) % 2:
            self.texto("ESPACIO >>", c.ANCHO - 150, 680, 28, c.NEGRO, borde=False)
        self.texto("ENTER: saltar historia", c.ANCHO - 140, 24, 22)

    def victoria(self, p, t, record):
        """Volteo: el tigre se encoge hasta ser lo que siempre fue."""
        self.reloj += 1 / c.FPS
        self.poner_fondo(self.fondo)
        if t < 1.2:
            self.sprite("tigre_ruge", 640, 700, 620 * (1 - 0.15 * t))
            self.texto("Volteaste...", c.ANCHO / 2, 90, 64)
        elif t < 2.4:
            self.sprite("sombra", 640, 700, 560 - 300 * (t - 1.2), alfa=200)
            self.texto("...y la sombra se encogió...", c.ANCHO / 2, 90, 64)
        else:
            self.sprite(self.quien()["frente"], 430, 650, 360)
            rebote = 10 * abs(math.sin(self.reloj * 5))
            self.sprite("gatito", 800, 650 - rebote, 200)
            self.texto("¡Era un gatito!", c.ANCHO / 2, 90, 96, (255, 220, 40))
            self.texto("Tres voces no hacen un tigre real.", c.ANCHO / 2, 175, 48)
            if p.dos_jugadores:
                self.texto("GANÓ JUGADOR 1", c.ANCHO / 2, 235, 36, c.AZUL)
            self.texto(f"{p.t:.1f} s   |   récord {record:.1f} s   |   ENTER: otra vez", c.ANCHO / 2, 690, 28)

    def derrota(self, p, t):
        self.reloj += 1 / c.FPS
        self.poner_fondo(self.fondo)
        self.velo((80, 0, 10), 120)
        self.sprite("tigre_ruge", 860, 710, 300 + 300 * min(1.0, t * 2))
        self.sprite(self.quien()["frente"], 360, 670, 360)
        self.texto("No te atreviste a voltear" if p.vidas > 0 else "¡TE ALCANZÓ!", c.ANCHO / 2, 90, 96, c.ROJO)
        self.texto("¿O solo era un rumor?", c.ANCHO / 2, 175, 48)
        if p.dos_jugadores:
            self.texto("GANÓ JUGADOR 2: EL TIGRE", c.ANCHO / 2, 235, 36, c.NARANJA)
        if t > 1:
            self.texto("ENTER: otra vez", c.ANCHO / 2, 690, 28)

    def pausa(self):
        self.velo((10, 10, 20), 170)
        self.texto("PAUSA", c.ANCHO / 2, 300, 96)
        self.texto("ESC: seguir   |   Q: menú", c.ANCHO / 2, 400, 36)

    def mostrar(self, dt):
        self.temblor = max(0.0, self.temblor - dt * 30)
        dx, dy = (random.uniform(-1, 1) * self.temblor for _ in range(2))
        self.pantalla.fill(c.NEGRO)
        self.pantalla.blit(self.lienzo, (dx, dy))
