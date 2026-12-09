"""No voltees. Ejecutar: python main.py"""

from pathlib import Path

import pygame

import config as c
from dibujo import ROJO, Dibujo
from partida import Partida
from sonidos import Sonidos

RECORD = Path(__file__).parent / "record.txt"

# Que letrero sale cuando pasa algo: dice quien y que consigue
LETREROS = {
    "testigo": ("J1: un testigo desmiente al tigre: -1 voz", c.AZUL),
    "tapones": ("J1: no oirás al próximo chismoso", c.AZUL),
    "corazon": ("J1: +1 de valor", c.AZUL),
    "tapones_uso": ("¡Los tapones te salvaron del chisme!", c.AZUL),
    "quitado": ("¡J1 le quitó el poder al tigre!", c.AZUL),
    "garra": ("J2: asustas el doble de rápido", c.NARANJA),
    "megafono": ("J2: tu próximo susto es en los 3", c.NARANJA),
    "zarpazo": ("¡SUSTO! -1 de valor", c.NARANJA),
    "choque": ("¡CHOQUE! -1 de valor", ROJO),
    "tigre_choque": ("¡El tigre se chocó!", c.AZUL),
    "desmentido": ("J1 desmintió el chisme", c.AZUL),
}
TEMBLOR = {"choque": 14, "zarpazo": 20, "voz": 10, "rugido": 16, "tigre_choque": 8}


class Practica:
    """Antes de jugar, cada persona aprieta sus teclas y ve moverse a su personaje."""

    TECLAS = {pygame.K_LEFT: ("<", 0, -1), pygame.K_RIGHT: (">", 0, 1), pygame.K_UP: ("^", 0, 0),
              pygame.K_a: ("A", 1, -1), pygame.K_d: ("D", 1, 1), pygame.K_w: ("W", 1, 0),
              pygame.K_s: ("S", 1, None)}

    def __init__(self, dos):
        self.faltan = set("<>^ADWS" if dos else "<>^")
        self.hechas = set()
        self.carriles, self.saltos = [0, 0], [0.0, 0.0]
        self.listo = self.ataque = 0.0

    def tecla(self, k):
        if k in self.TECLAS:
            letra, quien, lado = self.TECLAS[k]
            self.hechas.add(letra)
            if lado is None:
                self.ataque = 0.3
                return
            self.carriles[quien] = max(-1, min(1, self.carriles[quien] + lado))
            if lado == 0:
                self.saltos[quien] = 0.5

    def actualizar(self, dt):
        self.saltos = [max(0.0, s - dt) for s in self.saltos]
        self.ataque = max(0.0, self.ataque - dt)
        if self.faltan <= self.hechas:
            self.listo += dt
        return self.listo > 0.8


class Juego:
    def __init__(self, pantalla):
        self.dibujo = Dibujo(pantalla)
        self.sonidos = Sonidos()
        self.proximo_paso = 0.0
        self.escena = "titulo"          # titulo, elegir, practica, partida, pausa
        self.dos_jugadores = True
        self.partida = self.practica = None
        self.t_final = 0.0              # segundos desde que termino la partida
        self.record = float(RECORD.read_text()) if RECORD.exists() else 0.0
        self.abierto = True

    def empezar(self):
        self.partida = Partida(self.dos_jugadores)
        self.t_final = self.proximo_paso = 0.0
        self.escena = "partida"
        self.sonidos.empezar_musica()

    def tecla(self, k):
        if self.escena != "partida":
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
                self.practica = Practica(self.dos_jugadores)
                self.escena = "practica"
        elif self.escena == "practica":
            if k == pygame.K_ESCAPE:
                self.escena = "titulo"
            elif k == pygame.K_RETURN:
                self.empezar()
            else:
                self.practica.tecla(k)
        elif self.escena == "pausa":
            if k == pygame.K_ESCAPE:
                self.escena = "partida"
            elif k == pygame.K_q:
                self.escena = "titulo"
        else:
            self.tecla_partida(k)

    def tecla_partida(self, k):
        p = self.partida
        if p.estado in ("victoria", "derrota"):
            if k == pygame.K_RETURN and self.t_final > (5 if p.estado == "victoria" else 1):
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
            p.voltear(True)
        elif p.dos_jugadores and k == pygame.K_a:
            p.mover_tigre(-1)
        elif p.dos_jugadores and k == pygame.K_d:
            p.mover_tigre(1)
        elif p.dos_jugadores and k == pygame.K_w:
            p.saltar_tigre()
        elif p.dos_jugadores and k == pygame.K_s:
            p.atacar()

    def soltar(self, k):
        if k == pygame.K_SPACE and self.partida:
            self.partida.voltear(False)

    def actualizar(self, dt):
        if self.escena == "practica" and self.practica.actualizar(dt):
            self.empezar()
        if self.escena != "partida":
            self.sonidos.nivel_musica(0)
            return
        p = self.partida
        p.actualizar(dt)
        if p.estado in ("intro", "carrera", "cartel"):
            self.sonidos.nivel_musica(p.voces, 0.2 if p.estado == "cartel" else 0.55)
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
        if evento == "prueba":
            self.letrero(f"PRUEBA {self.partida.pruebas} de 3", c.VERDE)
            if self.partida.pruebas == 3:
                self.sonidos.tocar("duelo")
        elif evento in LETREROS:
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
        elif self.escena == "practica":
            d.practica(self.dos_jugadores, self.practica.hechas, self.practica, dt)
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
            elif evento.type == pygame.KEYUP:
                juego.soltar(evento.key)
        juego.actualizar(dt)
        juego.dibujar(dt)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
