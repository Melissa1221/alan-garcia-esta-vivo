"""No voltees. Ejecutar: python main.py"""

from pathlib import Path

import pygame

import config as c
from dibujo import Dibujo
from historia import ESCENAS
from partida import Partida
from sonidos import Sonidos

RECORD = Path(__file__).parent / "record.txt"

# Que letrero sale cuando pasa algo: dice quien y que consigue
LETREROS = {
    "zarpazo": ("¡TE ALCANZÓ! -1 vida", c.NARANJA),
    "choque": ("¡CHOQUE! -1 vida", c.ROJO),
    "tigre_choque": ("¡El tigre se chocó!", c.AZUL),
    "corazon": ("+1 VIDA", c.ROJO),
    "escudo": ("¡ESCUDO!", c.AZUL),
    "escudo_roto": ("¡El escudo te salvó!", c.AZUL),
    "mentira": ("¡ES MENTIRA! El tigre se encoge", c.AZUL),
    "quitado": ("¡Le quitaste el megáfono al tigre!", c.AZUL),
    "megafono": ("¡El tigre tiene el megáfono!", c.NARANJA),
    "susto": ("¡SUSTO! Espera a que deje de rugir", c.NARANJA),
}
# Chispas de colores: donde salen y de que color
CHISPAS = {"corazon": c.ROJO, "escudo": c.AZUL, "mentira": c.AZUL, "quitado": c.NARANJA,
           "escudo_roto": c.AZUL, "choque": (150, 140, 130), "zarpazo": c.NARANJA}
TEMBLOR = {"choque": 14, "zarpazo": 20, "tigre_choque": 8, "voz": 12, "rugido": 16, "mirada": 10, "susto": 22}
LETRAS_POR_SEGUNDO = 45


class Historia:
    """Avanza la novela visual: escena, linea y cuantas letras ya se escribieron."""

    def __init__(self):
        self.escena = self.linea = 0
        self.letras = 0.0

    def texto(self):
        return ESCENAS[self.escena]["lineas"][self.linea][1]

    def siguiente(self):
        """ESPACIO: si la linea se esta escribiendo, la completa; si no, pasa a la otra.
        Devuelve True cuando ya no quedan lineas."""
        if self.letras < len(self.texto()):
            self.letras = 999
            return False
        self.letras, self.linea = 0.0, self.linea + 1
        if self.linea == len(ESCENAS[self.escena]["lineas"]):
            self.escena, self.linea = self.escena + 1, 0
        return self.escena == len(ESCENAS)

    def actualizar(self, dt):
        antes = int(self.letras)
        self.letras += dt * LETRAS_POR_SEGUNDO
        return int(self.letras) > antes and antes < len(self.texto())

    def grito(self):
        """En las escenas donde alguien grita, suena el rugido al empezar."""
        return self.linea == 0 and self.letras == 0 and "grito" in ESCENAS[self.escena]


class Juego:
    def __init__(self, pantalla):
        self.dibujo = Dibujo(pantalla)
        self.sonidos = Sonidos()
        self.proximo_paso = 0.0
        self.escena = "titulo"          # titulo, elegir, historia, partida, pausa
        self.dos_jugadores = True
        self.partida = self.historia = None
        self.vistos = set()             # potenciadores ya explicados: no se repite al reintentar
        self.t_final = 0.0              # segundos desde que termino la partida
        self.record = float(RECORD.read_text()) if RECORD.exists() else 0.0
        self.abierto = True

    def empezar(self):
        self.partida = Partida(self.dos_jugadores, vistos=self.vistos)
        self.dibujo.particulas.clear()
        self.dibujo.grito = None
        self.t_final = self.proximo_paso = 0.0
        self.escena = "partida"
        self.sonidos.empezar_musica()

    def tecla(self, k):
        if self.escena not in ("partida", "historia"):
            self.sonidos.tocar("boton")
        if self.escena == "titulo":
            if k == pygame.K_ESCAPE:
                self.abierto = False
            elif k in (pygame.K_LEFT, pygame.K_RIGHT):
                self.dos_jugadores = k == pygame.K_RIGHT
            elif k in (pygame.K_SPACE, pygame.K_RETURN):
                self.escena = "elegir"
        elif self.escena == "elegir":
            if k == pygame.K_ESCAPE:
                self.escena = "titulo"
            elif k in (pygame.K_LEFT, pygame.K_RIGHT):
                self.dibujo.personaje = "chica" if k == pygame.K_LEFT else "chico"
            elif k in (pygame.K_SPACE, pygame.K_RETURN):
                self.historia = Historia()
                self.escena = "historia"
        elif self.escena == "historia":
            if k == pygame.K_ESCAPE:
                self.escena = "titulo"
            elif k == pygame.K_RETURN or (k == pygame.K_SPACE and self.historia.siguiente()):
                self.empezar()
        elif self.escena == "pausa":
            if k == pygame.K_ESCAPE:
                self.escena = "partida"
            elif k == pygame.K_q:
                self.escena = "titulo"
        else:
            self.tecla_partida(k)

    def tecla_partida(self, k):
        p = self.partida
        if p.estado == "victoria" and p.dos_jugadores and k == pygame.K_s:
            self.sonidos.tocar("miau")                 # J2 era el gatito: puede maullar
            self.dibujo.chispas(620, 640, c.NARANJA, 12, 300)
        if p.estado in ("victoria", "derrota"):
            if k == pygame.K_RETURN and self.t_final > (5.2 if p.estado == "victoria" else 1):
                self.empezar()
            elif k == pygame.K_ESCAPE:
                self.escena = "titulo"
        elif k == pygame.K_ESCAPE:
            self.escena = "pausa"
        elif k == pygame.K_LEFT:
            p.mover(-1)
        elif k == pygame.K_RIGHT:
            p.mover(1)
        elif k == pygame.K_UP:
            p.saltar()
        elif k == pygame.K_SPACE:
            p.voltear()
        elif p.dos_jugadores and k == pygame.K_a:
            p.mover_tigre(-1)
        elif p.dos_jugadores and k == pygame.K_d:
            p.mover_tigre(1)
        elif p.dos_jugadores and k == pygame.K_w:
            p.saltar_tigre()
        elif p.dos_jugadores and k == pygame.K_s:
            p.atacar()
        elif p.dos_jugadores and k == pygame.K_q:      # zarpazo en diagonal a la izquierda
            p.atacar(-1)
        elif p.dos_jugadores and k == pygame.K_e:      # zarpazo en diagonal a la derecha
            p.atacar(1)

    def soltar(self, k):
        if k == pygame.K_SPACE and self.partida:
            self.partida.voltear(False)

    def actualizar(self, dt):
        if self.escena == "historia":
            if self.historia.grito():
                self.sonidos.tocar("voz")
            if self.historia.actualizar(dt) and int(self.historia.letras) % 2:
                self.sonidos.tocar("letra")
        if self.escena != "partida":
            self.sonidos.nivel_musica(0)
            return
        p = self.partida
        p.actualizar(dt)
        if p.estado in ("intro", "carrera"):
            capas = 2 if p.progreso() < 0.5 else 3     # la melodia desde el inicio; los tambores desde la mitad
            self.sonidos.nivel_musica(capas)
        elif p.estado in ("duda", "torre"):            # en la torre la musica baja: queda el latido
            self.sonidos.nivel_musica(1 + (p.miradas == 0), 0.3)
        if p.estado == "carrera" and p.ella.salto <= 0 and p.t >= self.proximo_paso:
            self.sonidos.tocar("paso", 0.5)
            self.proximo_paso = p.t + 14 / p.velocidad()
        if p.estado in ("victoria", "derrota"):
            self.t_final += dt
        for evento in p.eventos:
            self.reaccionar(evento)
        p.eventos.clear()

    def reaccionar(self, evento):
        d = self.dibujo
        self.sonidos.tocar(evento)
        d.temblor = max(d.temblor, TEMBLOR.get(evento, 0))
        if evento in ("victoria", "derrota"):
            self.sonidos.parar_musica()
        if evento in CHISPAS:
            d.chispas(*d.pos_ella, CHISPAS[evento], 26 if evento in ("choque", "zarpazo") else 20)
        if evento == "voz":
            d.grito = (("gorra", "audifonos", "abuelo")[self.partida.voces - 1], d.reloj)
        if evento in LETREROS:
            self.letrero(*LETREROS[evento])
        elif evento == "victoria" and (not self.record or self.partida.t < self.record):
            self.record = self.partida.t
            RECORD.write_text(f"{self.record:.2f}")

    def letrero(self, texto, color):
        d = self.dibujo
        d.mensaje, d.color_mensaje, d.mensaje_hasta = texto, color, d.reloj + 1.4

    def dibujar(self, dt):
        d, p = self.dibujo, self.partida
        if self.escena == "titulo":
            d.titulo(self.dos_jugadores, self.record)
        elif self.escena == "elegir":
            d.elegir()
        elif self.escena == "historia":
            h = self.historia
            d.historia(h.escena, h.linea, int(h.letras), self.dos_jugadores)
        elif p.estado in ("duda", "torre"):
            d.torre_escena(p, 0 if self.escena == "pausa" else dt)
            if self.escena == "pausa":
                d.pausa()
        elif p.estado == "victoria":
            d.victoria(p, self.t_final, self.record)
        elif p.estado == "derrota":
            d.derrota(p, self.t_final)
        else:
            d.carrera(p, 0 if self.escena == "pausa" else dt)
            if self.escena == "pausa":
                d.pausa()
        d.mostrar(dt)


def main():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    pantalla = pygame.display.set_mode((c.ANCHO, c.ALTO), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption("No voltees")
    reloj = pygame.time.Clock()
    juego = Juego(pantalla)
    while juego.abierto:
        dt = min(reloj.tick(c.FPS) / 1000, 0.05)
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                juego.abierto = False
            elif evento.type == pygame.WINDOWFOCUSLOST and juego.escena == "partida":
                juego.escena = "pausa"
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_p:      # lejos de A, S, D, W
                    pygame.display.toggle_fullscreen()
                else:
                    juego.tecla(evento.key)
        juego.actualizar(dt)
        juego.dibujar(dt)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
