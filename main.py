"""No voltees. Ejecutar: python main.py"""

from pathlib import Path

import pygame

import config as c
from dibujo import AVISOS, GRITONES, Dibujo
from historia import ESCENAS
from partida import Partida
from sonidos import Sonidos

RECORD = Path(__file__).parent / "record.txt"

# Letrero de cada evento: la primera vez explica, despues solo una o dos palabras (como en los
# runners del genero, que enseñan una vez y luego confian en el icono). None = no hay letrero
# (los potenciadores se explican la primera vez con la frase de arriba, aviso_premio).
LETREROS = {
    "zarpazo": ("¡TANQUE! -1 vida", "-1", c.NARANJA),
    "patadita": ("¡PATADITA! Te mandó para atrás", "¡PATADITA!", c.ROJO),
    "choque": ("¡CHOQUE! -1 vida", "-1", c.ROJO),
    "tigre_choque": ("¡Alan se chocó!", "¡Se chocó!", c.AZUL),
    "corazon": (None, "+1", c.ROJO),
    "escudo": (None, "¡ESCUDO!", c.AZUL),
    "escudo_roto": ("¡El escudo te salvó!", "¡Salvada!", c.AZUL),
    "mentira": (None, "¡FALSO!", c.AZUL),
    "quitado": (None, "¡TURBO!", c.AZUL),
    "caballo": (None, "¡A CABALLO!", c.NARANJA),
    "susto": ("¡SALIÓ MOVIDA! Espera que se calle", "¡MOVIDA!", c.NARANJA),
    "tren": ("¡VIENE EL TREN! Cámbiate de carril", None, c.AMARILLO),
    "llanta_acierta": ("¡LLANTAZO A ALAN!", "¡LLANTAZO!", c.AZUL),
    # Poderes: la primera vez los explica la frase de arriba; despues, su nombre (el GAAA ya lo grita en grande)
    "tu_combi": (None, "¡LA COMBI!", c.AZUL), "tu_llanta": (None, "¡LLANTA!", c.AZUL),
    "tu_yape": (None, "¡YAPEO!", c.VERDE), "tu_bebito": (None, "¡BEBITO FIU FIU!", c.AZUL),
    "tu_novayan": (None, "¡NO VAYAN!", c.AZUL), "alan_caballo": (None, "¡CABALLO VIEJO!", c.NARANJA),
    "alan_patada": (None, "¡SALTA EL CONO!", c.NARANJA), "alan_imbeciles": (None, "¡IMBÉCILES!", c.NARANJA),
    "alan_plata": (None, "¡LA PLATA!", c.NARANJA), "alan_reggaeton": (None, "¡FLECHAS AL REVÉS!", c.NARANJA),
    "alan_tren": (None, "¡TREN A TU CARRIL!", c.NARANJA),
}
CHISPAS = {"corazon": c.ROJO, "escudo": c.AZUL, "mentira": c.AZUL, "quitado": c.NARANJA,
           "escudo_roto": c.AZUL, "choque": (150, 140, 130), "zarpazo": c.NARANJA, "patadita": c.ROJO,
           "caja": c.AMARILLO, "atropella": (150, 140, 130), "tu_yape": c.VERDE, "tu_gaaa": c.AMARILLO}
TEMBLOR = {"tu_gaaa": 22, "atropella": 8, "llanta_acierta": 12, "alan_imbeciles": 12,
           "patadita": 12, "choque": 14, "zarpazo": 20, "tigre_choque": 8, "voz": 12, "rugido": 16, "mirada": 10, "susto": 22}
LETRAS_POR_SEGUNDO = 45


class Historia:
    """Estado de la novela visual: escena, linea y letras ya escritas."""

    def __init__(self):
        self.escena = self.linea = 0
        self.letras = 0.0

    def texto(self):
        return ESCENAS[self.escena]["lineas"][self.linea][1]

    def siguiente(self):
        """Completa la linea o pasa a la siguiente. True cuando se acaban."""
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
        return self.linea == 0 and self.letras == 0 and "grito" in ESCENAS[self.escena]


class Juego:
    def __init__(self, pantalla):
        self.dibujo = Dibujo(pantalla)
        self.sonidos = Sonidos()
        self.proximo_paso = 0.0
        self.escena = "titulo"          # titulo, elegir, historia, partida, pausa
        self.dos_jugadores = False
        self.partida = self.historia = None
        self.t_final = 0.0              # segundos desde que termino la partida
        self.record = float(RECORD.read_text()) if RECORD.exists() else 0.0
        self.abierto = True

    def empezar(self):
        self.partida = Partida(self.dos_jugadores)
        self.dibujo.particulas.clear()
        self.dibujo.grito = None
        self.t_final = self.proximo_paso = 0.0
        self.vistos = set()             # eventos que ya pasaron en esta partida
        self.dibujo.vistos = self.vistos
        self.escena = "partida"
        self.sonidos.empezar_musica()
        self.sonidos.parar_cancion()

    def tecla(self, k):
        if self.escena not in ("partida", "historia"):
            self.sonidos.tocar("boton")
        if self.escena == "titulo":
            if k == pygame.K_ESCAPE:
                self.abierto = False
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
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER) or (   # ENTER salta; ESPACIO o → avanzan
                    k in (pygame.K_SPACE, pygame.K_RIGHT) and self.historia.siguiente()):
                self.empezar()
        elif self.escena == "pausa":
            if k in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self.escena = "partida"
            elif k == pygame.K_q:
                self.escena = "titulo"
            elif k in (pygame.K_LEFT, pygame.K_RIGHT):
                paso = 0.2 if k == pygame.K_RIGHT else -0.2
                self.sonidos.volumen = round(min(1.0, max(0.0, self.sonidos.volumen + paso)), 1)
        else:
            self.tecla_partida(k)

    def clic(self, pos):
        """El mouse hace lo mismo que la tecla de la pantalla en la que estas."""
        if self.escena == "elegir":
            self.dibujo.personaje = "chica" if pos[0] < c.ANCHO / 2 else "chico"
        if self.escena in ("titulo", "elegir", "historia"):
            self.tecla(pygame.K_SPACE)
        elif self.escena == "pausa":
            self.escena = "partida"

    def tecla_partida(self, k):
        p = self.partida
        if p.estado in ("victoria", "derrota"):
            if k == pygame.K_RETURN and self.t_final > (5.6 if p.estado == "victoria" else 1):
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
        elif p.dos_jugadores and k == pygame.K_q:
            p.atacar(-1)
        elif p.dos_jugadores and k == pygame.K_e:
            p.atacar(1)

    def actualizar(self, dt):
        if self.escena == "historia":
            if self.historia.grito():
                self.sonidos.tocar("voz")
            if self.historia.actualizar(dt) and int(self.historia.letras) % 3 == 0:
                self.sonidos.tocar("letra")
        if self.escena != "partida":
            self.sonidos.nivel_musica(0)
            self.sonidos.cancion(False)
            return
        p = self.partida
        p.actualizar(dt)
        if p.estado in ("intro", "carrera"):
            capas = 2 if p.progreso() < 0.5 else 3     # los tambores entran a la mitad
            self.sonidos.cancion(True)
            self.sonidos.nivel_musica(0 if self.sonidos.hay_cancion() else capas)
        elif p.estado in ("duda", "torre"):
            self.sonidos.parar_cancion()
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
        if evento == "caballo":                 # el caballo de la pista tambien trae su cancion
            self.sonidos.tocar("alan_caballo")
        d.temblor = max(d.temblor, min(10, TEMBLOR.get(evento, 0)))     # tope: en un proyector marea
        if evento in ("victoria", "derrota"):
            self.sonidos.parar_musica()
            self.sonidos.parar_cancion()
        if evento in CHISPAS:
            d.chispas(*d.pos_ella, CHISPAS[evento], 26 if evento in ("choque", "zarpazo") else 20)
        if evento in ("corazon", "escudo", "mentira", "quitado"):     # agarraste algo: onda y destello
            d.onda(*d.pos_ella, CHISPAS[evento])
        if evento == "voz":
            d.grito = (GRITONES[self.partida.gritos - 1], d.reloj)
        elif evento == "castillo":
            d.grito = ("castillo", d.reloj)
            self.sonidos.tocar("voz")
        if evento in LETREROS:
            primera, despues, color = LETREROS[evento]
            texto = despues if evento in self.vistos else primera
            if texto:
                self.letrero(texto, color)
        elif evento == "victoria" and (not self.record or self.partida.t < self.record):
            self.record = self.partida.t
            RECORD.write_text(f"{self.record:.2f}")
        if evento in AVISOS and evento in self.vistos and evento != "tu_gaaa":   # el GAAA dibuja sus anillos con ese reloj      # ya lo conoce: no se repite la explicacion
            self.partida.aviso_premio = 0.0
        self.vistos.add(evento)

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
                d.pausa(self.sonidos.volumen)
        elif p.estado == "victoria":
            d.victoria(p, self.t_final, self.record)
        elif p.estado == "derrota":
            d.derrota(p, self.t_final)
        else:
            d.carrera(p, 0 if self.escena == "pausa" else dt)
            if self.escena == "pausa":
                d.pausa(self.sonidos.volumen)
        d.mostrar(dt)


def main():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    pantalla = pygame.display.set_mode((c.ANCHO, c.ALTO), pygame.SCALED | pygame.RESIZABLE)
    pygame.display.set_caption("Alan García está vivo")
    reloj = pygame.time.Clock()
    juego = Juego(pantalla)
    while juego.abierto:
        dt = min(reloj.tick(c.FPS) / 1000, 0.05)
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                juego.abierto = False
            elif evento.type == pygame.WINDOWFOCUSLOST and juego.escena == "partida":
                juego.escena = "pausa"
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                juego.clic(evento.pos)
            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_p:      # lejos de las teclas de J2
                    pygame.display.toggle_fullscreen()
                elif evento.key == pygame.K_F1:
                    juego.dibujo.ver_cajas = not juego.dibujo.ver_cajas
                else:
                    juego.tecla(evento.key)
        juego.actualizar(dt)
        juego.dibujar(dt)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
