"""Efectos sintetizados con ondas, mas la cancion (musica/) y los memes de los poderes (audios/)."""

import math
import random
from array import array
from pathlib import Path

import pygame

HZ = 22050
# Cancion de la carrera; si falta el archivo, suena la musica sintetizada
CANCION = Path(__file__).parent / "musica" / "imbeciles.mp3"
# Memes de los poderes (tu_gaaa.ogg, alan_plata.ogg...), recortados con herramientas/audios.py
MEMES = Path(__file__).parent / "audios"
CANAL_MEME, CANAL_MEME_ALAN = 3, 4      # uno por bando: tu meme y el de Alan no se cortan


def onda(fase, forma):
    if forma == "seno":
        return math.sin(fase * 2 * math.pi)
    if forma == "cuadrada":
        return 1.0 if fase % 1 < 0.5 else -1.0
    if forma == "sierra":
        return 2 * (fase % 1) - 1
    return random.uniform(-1, 1)


def tono(desde, hasta, dura, forma="seno", fuerza=0.5, ataque=0.005):
    """Barre de una frecuencia a otra y se apaga."""
    n, fase, muestras = int(dura * HZ), 0.0, []
    for i in range(n):
        k = i / n
        fase += (desde + (hasta - desde) * k) / HZ
        muestras.append(onda(fase, forma) * fuerza * (1 - k) ** 1.5 * min(1, i / (ataque * HZ)))
    return muestras


def suavizar(muestras, cuanto):
    """Filtro pasa bajos."""
    salida, y = [], 0.0
    for x in muestras:
        y += (x - y) * cuanto
        salida.append(y)
    return salida


def juntar(*capas):
    """Mezcla capas (segundo de inicio, muestras)."""
    largo = max(int(t * HZ) + len(m) for t, m in capas)
    mezcla = [0.0] * largo
    for t, m in capas:
        inicio = int(t * HZ)
        for i, x in enumerate(m):
            mezcla[inicio + i] += x
    return mezcla


def escala(notas, paso, dura=0.16, forma="cuadrada", fuerza=0.22):
    return juntar(*[(i * paso, tono(f, f, dura, forma, fuerza)) for i, f in enumerate(notas)])


def cambiar_tono(muestras, factor):
    """Leer las muestras mas rapido sube el tono; mas lento lo baja (y cambia la duracion)."""
    return [muestras[int(i * factor)] for i in range(int(len(muestras) / factor))]


def a_sonido(muestras):
    """Normaliza antes de convertir: si la mezcla pasa de 1, se baja entera en vez de recortarla."""
    pico = max(1.0, max(map(abs, muestras)))
    return pygame.mixer.Sound(buffer=array("h", [int(x / pico * 32000) for x in muestras]).tobytes())


def rugido(dura, fuerza):
    grave = tono(130, 55, dura, "sierra", 0.7, 0.05)
    tiembla = [x * (0.65 + 0.35 * math.sin(i / HZ * 2 * math.pi * 28)) for i, x in enumerate(grave)]
    return [x * fuerza for x in suavizar(juntar((0, tiembla), (0, tono(1, 1, dura, "ruido", 0.6, 0.05))), 0.16)]


def efectos():
    golpe = suavizar(tono(1, 1, 0.22, "ruido", 1.6), 0.25)
    bocina = suavizar(juntar((0, tono(311, 311, 0.7, "cuadrada", 0.2, 0.05)), (0, tono(392, 392, 0.7, "cuadrada", 0.2, 0.05))), 0.3)
    traqueteo = tono(1, 1, 0.4, "ruido", 0.9, 0.05)       # ruido cortado 14 veces por segundo
    orugas = suavizar([x * (0.5 + 0.5 * math.sin(i / HZ * 2 * math.pi * 14)) for i, x in enumerate(traqueteo)], 0.08)
    return {
        "carril": tono(420, 620, 0.07, "seno", 0.28),
        "salto": tono(300, 760, 0.2, "seno", 0.4),
        "tigre_carril": tono(150, 105, 0.09, "sierra", 0.22),
        "tigre_salto": tono(110, 260, 0.22, "sierra", 0.25),
        "carga": juntar((0, orugas), (0, tono(60, 45, 0.4, "seno", 0.6))),       # el tanque rodando
        "fallo": suavizar(tono(1, 1, 0.16, "ruido", 0.8), 0.5),
        "zarpazo": juntar((0, rugido(0.6, 1.0)), (0, golpe), (0, tono(80, 30, 0.3, "seno", 0.9)),
                          (0.02, suavizar(tono(1, 1, 0.12, "ruido", 1.2), 0.8))),
        "choque": juntar((0, golpe), (0, tono(160, 60, 0.25, "seno", 0.5))),
        "tigre_choque": juntar((0, golpe), (0.1, tono(500, 250, 0.2, "seno", 0.35)), (0.3, tono(420, 200, 0.25, "seno", 0.3))),
        "rugido": rugido(0.9, 0.9),
        "voz": juntar((0, rugido(1.2, 0.9)), (0, tono(880, 660, 0.25, "seno", 0.15)), (0.28, tono(880, 660, 0.4, "seno", 0.15))),
        "foto_borrosa": juntar((0, tono(1800, 1500, 0.04, "cuadrada", 0.3)), (0.07, tono(1100, 900, 0.06, "cuadrada", 0.3)),
                               (0.2, tono(330, 300, 0.2, "cuadrada", 0.2))),
        "paso": suavizar(tono(1, 1, 0.05, "ruido", 0.35), 0.3),
        "boton": tono(600, 800, 0.08, "seno", 0.35),
        "corazon": escala((587, 740, 880), 0.09, 0.22, "seno", 0.4),
        "escudo": escala((392, 587, 784), 0.07, 0.25, "seno", 0.4),
        "escudo_roto": juntar((0, tono(1400, 500, 0.3, "cuadrada", 0.2)), (0, golpe)),
        "mentira": escala((784, 659, 523, 392), 0.07, 0.2, "seno", 0.35),
        "quitado": escala((523, 784, 1047), 0.07),
        "caballo": juntar(*[(t, suavizar(tono(1, 1, 0.04, "ruido", 0.7), 0.2)) for t in (0, 0.08, 0.25, 0.33, 0.5, 0.58)]),  # ta-ká
        "inhala": suavizar(tono(1, 1, 0.55, "ruido", 0.5, 0.4), 0.15),
        "mirada": juntar((0, tono(1800, 1500, 0.04, "cuadrada", 0.3)), (0.07, tono(1100, 900, 0.06, "cuadrada", 0.3)),
                         (0, tono(90, 55, 0.4, "seno", 0.8))),
        "susto": juntar((0, rugido(0.5, 1.0)), (0, tono(900, 300, 0.25, "cuadrada", 0.25))),
        "letra": tono(900, 700, 0.02, "seno", 0.12),
        "amaga": tono(300, 700, 0.35, "seno", 0.3),                       # sube: va a patear
        "patadita": juntar((0, golpe), (0, tono(140, 50, 0.2, "seno", 0.9)), (0.12, tono(500, 250, 0.15, "seno", 0.3))),
        "caja": escala((659, 784, 988, 1319), 0.05, 0.12, "cuadrada", 0.16),
        "caja_alan": escala((330, 392, 494, 659), 0.05, 0.12, "cuadrada", 0.12),    # la de Alan, mas grave
        "poder_listo": escala((1047, 1568), 0.08, 0.2, "seno", 0.35),
        "atropella": juntar((0, golpe), (0, tono(220, 90, 0.18, "seno", 0.4))),
        "llanta_acierta": juntar((0, golpe), (0.06, tono(700, 250, 0.3, "seno", 0.4))),
        "alan_tren": bocina,
        "lapices": juntar(*[(i * 0.06, tono(2400, 1200, 0.05, "seno", 0.25)) for i in range(3)], (0.2, golpe)),
        "tren": bocina,
        "pito": bocina,
        "torre": escala((523, 659, 784), 0.1, 0.25, "seno", 0.4),
        "derrota": juntar((0, rugido(1.4, 0.9)), (0.2, escala((392, 330, 262, 196), 0.2, 0.35, "seno", 0.3))),
        # grito que baja de tono, la cara que cae y celebracion
        "victoria": juntar((0, cambiar_tono(rugido(0.9, 0.9), 0.6)), (0.7, tono(600, 150, 0.4, "seno", 0.5)),
                           (0.9, escala((523, 659, 784, 1047, 784, 1047, 1319), 0.11, 0.3, "seno", 0.3))),
    }


# Melodia pentatonica en corcheas. 0 = silencio
LA4, DO5, RE5, MI5, SOL5, LA5, SOL4 = 440, 523, 587, 659, 784, 880, 392
MELODIA = (MI5, 0, SOL5, MI5, RE5, 0, DO5, RE5,   MI5, 0, 0, 0, LA4, 0, DO5, 0,
           RE5, 0, MI5, RE5, DO5, 0, LA4, SOL4,  LA4, 0, 0, 0, 0, 0, 0, 0,
           LA5, 0, SOL5, MI5, SOL5, 0, MI5, RE5,  MI5, 0, RE5, DO5, RE5, 0, 0, 0,
           DO5, 0, RE5, MI5, SOL5, 0, MI5, 0,    LA5, 0, 0, 0, SOL5, MI5, RE5, 0)


def pulsada(f, fuerza=0.22):
    """Cuerda pulsada: ataque inmediato, se apaga rapido, con su octava."""
    return juntar((0, tono(f, f, 0.45, "seno", fuerza, 0.002)), (0, tono(f * 2, f * 2, 0.2, "seno", fuerza * 0.35, 0.002)))


def musica():
    """Tres capas del mismo largo; nivel_musica decide cuantas suenan."""
    negra = 60 / 150
    bajo = (110, 110, 131, 98) * 2
    base, melodia, alarma = [], [], []
    for compas, nota in enumerate(bajo):
        for tiempo in range(4):
            t = (compas * 4 + tiempo) * negra
            base.append((t, tono(120, 45, 0.16, "seno", 0.55)))
            base.append((t, tono(nota, nota, negra * 0.9, "sierra", 0.14)))
            base.append((t + negra / 2, tono(1, 1, 0.04, "ruido", 0.12)))
            if tiempo in (0, 2):
                alarma.append((t, tono(85, 38, 0.35, "seno", 0.9)))
            alarma.append((t + negra / 2, tono(nota * 4, nota * 4, 0.08, "cuadrada", 0.06)))
    for k, f in enumerate(MELODIA):
        if f:
            melodia.append((k * negra / 2, pulsada(f)))
    largo = int(len(bajo) * 4 * negra * HZ)
    return [a_sonido((juntar(*capa) + [0.0] * largo)[:largo]) for capa in (base, melodia, alarma)]


class Sonidos:
    def __init__(self):
        self.activo = pygame.mixer.get_init() is not None
        if not self.activo:
            return
        pygame.mixer.set_num_channels(24)
        pygame.mixer.set_reserved(5)         # 3 capas de musica y los dos memes
        self.memes = {f.stem: pygame.mixer.Sound(str(f)) for f in MEMES.glob("*.ogg")}
        crudos = efectos()
        self.efectos = {nombre: a_sonido(m) for nombre, m in crudos.items()}
        # Los sonidos frecuentes varian un poco de tono para no cansar
        self.variantes = {n: [a_sonido(cambiar_tono(crudos[n], f)) for f in (0.9, 1.0, 1.12)]
                          for n in ("carril", "salto", "paso", "tigre_carril", "letra", "voz", "choque", "tigre_choque", "fallo", "carga")}
        self.capas = musica()
        self.cancion_estado = "parada"         # parada, sonando o en pausa
        self.volumen = 1.0                     # volumen de la musica, se cambia en la pausa

    def hay_cancion(self):
        return self.activo and CANCION.exists()

    def cancion(self, sonar):
        """Toca, pausa o retoma la cancion de la carrera."""
        if not self.hay_cancion():
            return
        if sonar and self.cancion_estado == "parada":
            pygame.mixer.music.load(str(CANCION))
            pygame.mixer.music.play(-1)
        elif sonar and self.cancion_estado == "en pausa":
            pygame.mixer.music.unpause()
        elif not sonar and self.cancion_estado == "sonando":
            pygame.mixer.music.pause()
        if sonar:
            fondo = 0.15 if self.suena_meme() else 0.6     # baja para que se oiga el meme
            pygame.mixer.music.set_volume(fondo * self.volumen)
            self.cancion_estado = "sonando"
        elif self.cancion_estado == "sonando":
            self.cancion_estado = "en pausa"

    def suena_meme(self):
        return any(pygame.mixer.Channel(k).get_busy() for k in (CANAL_MEME, CANAL_MEME_ALAN))

    def parar_cancion(self):
        if self.hay_cancion():
            pygame.mixer.music.stop()
            self.cancion_estado = "parada"

    def tocar(self, nombre, volumen=1.0):
        if self.activo and nombre in self.memes:
            canal = CANAL_MEME_ALAN if nombre.startswith("alan") else CANAL_MEME
            pygame.mixer.Channel(canal).play(self.memes[nombre])
        elif self.activo and nombre in self.efectos:
            sonido = self.efectos[nombre]
            if nombre in self.variantes:
                sonido = random.choice(self.variantes[nombre])
            canal = sonido.play()
            if canal:
                canal.set_volume(volumen)

    def empezar_musica(self):
        if self.activo:
            for i, capa in enumerate(self.capas):
                pygame.mixer.Channel(i).play(capa, loops=-1)
                pygame.mixer.Channel(i).set_volume(0)

    def nivel_musica(self, voces, volumen=0.55):
        if self.activo:
            for i in range(3):
                pygame.mixer.Channel(i).set_volume(volumen * self.volumen if voces > i else 0)

    def parar_musica(self):
        if self.activo:
            for i in range(3):
                pygame.mixer.Channel(i).fadeout(150)
