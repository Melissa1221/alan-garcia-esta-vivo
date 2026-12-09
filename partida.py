"""Las reglas del juego. No dibuja nada ni usa pygame, asi se puede probar sola.

Jugador 1 (la corredora): esquiva obstaculos y llega a la torre. Ahi tiene que voltear.
Jugador 2 (el tigre): corre detras, salta, choca igual que ella, y se lanza para alcanzarla.
"""

import random

import config as c

CARRILES = (-1, 0, 1)


class Cosa:
    """Un obstaculo que viene por la pista."""

    def __init__(self, tipo, carril):
        self.tipo, self.carril, self.z = tipo, carril, float(c.Z_APARECE)
        self.paso_ella = False


class Corredor:
    """Lo que comparten ella y el tigre: los dos cambian de carril y saltan igual."""

    def __init__(self):
        self.carril = 0
        self.x = 0.0            # posicion dibujada, se desliza hacia el carril
        self.salto = 0.0        # segundos que le quedan en el aire
        self.descanso = 0.0     # segundos que faltan para poder saltar otra vez

    def mover(self, lado):
        antes, self.carril = self.carril, max(-1, min(1, self.carril + lado))
        return self.carril != antes

    def saltar(self):
        if self.salto > 0 or self.descanso > 0:
            return False
        self.salto, self.descanso = c.DURA_SALTO, c.DURA_SALTO + c.ATERRIZAJE
        return True

    def en_el_aire(self):
        return 0.06 < self.salto < c.DURA_SALTO - 0.03

    def choca_con(self, cosa):
        return cosa.carril == self.carril and not (cosa.tipo in c.BAJOS and self.en_el_aire())

    def actualizar(self, dt):
        self.salto = max(0.0, self.salto - dt)
        self.descanso = max(0.0, self.descanso - dt)
        paso, falta = dt / c.TIEMPO_CARRIL, self.carril - self.x
        self.x = float(self.carril) if abs(falta) <= paso else self.x + (paso if falta > 0 else -paso)


class Partida:
    RELOJES = ("invulnerable", "freno", "recarga", "mareo", "golpe_visible", "aviso_no_voltees")

    def __init__(self, dos_jugadores=False, semilla=None):
        self.azar = random.Random(semilla)
        self.dos_jugadores = dos_jugadores
        self.estado = "intro"           # intro, carrera, cartel, duelo, victoria, derrota
        self.t = 0.0
        self.recorrido = 0.0            # cuanto avanzo hacia la torre
        self.eventos = []               # lo que acaba de pasar: para efectos y sonido
        self.cosas = []
        self.ella, self.tigre = Corredor(), Corredor()
        for reloj in self.RELOJES:
            setattr(self, reloj, 0.0)
        self.vidas = c.VIDAS
        self.carga = 0.0                # > 0 mientras el tigre se prepara para lanzarse
        self.recarga_total = 1.0
        self.volteando = False          # esta manteniendo ESPACIO
        self.giro = 0.0                 # cuanto lleva volteando
        self.cartel = self.tiempo_duelo = 0.0
        self.proxima_fila = c.FIN_INTRO
        self.ultima_fila = None
        self.ia_espera = 0.0

    def progreso(self):
        return min(1.0, self.recorrido / c.META)

    # ---------- jugador 1 ----------

    def mover(self, lado):
        """En la torre tambien puede esquivar, pero moverse reinicia el giro."""
        if self.estado in ("carrera", "duelo") and self.ella.mover(lado):
            self.giro = 0.0
            self.eventos.append("carril")

    def saltar(self):
        if self.estado in ("carrera", "duelo") and self.ella.saltar():
            self.eventos.append("salto")

    def voltear(self, apretado):
        """Solo en la torre se puede voltear. Antes, el juego le recuerda: ¡no voltees!"""
        self.volteando = apretado
        if apretado and self.estado == "carrera":
            self.aviso_no_voltees = 0.9
            self.eventos.append("no_voltees")

    # ---------- jugador 2 ----------

    def mover_tigre(self, lado):
        if self.estado in ("carrera", "duelo") and self.carga <= 0 and self.tigre.mover(lado):
            self.eventos.append("tigre_carril")

    def saltar_tigre(self):
        if self.estado == "carrera" and self.carga <= 0 and self.tigre.saltar():
            self.eventos.append("tigre_salto")

    def puede_atacar(self):
        return (self.estado in ("carrera", "duelo") and self.recarga <= 0 and self.carga <= 0
                and self.mareo <= 0 and self.tigre.salto <= 0)

    def atacar(self):
        """El tigre se lanza sobre su carril. Antes avisa: el carril se pinta de naranja."""
        if not self.puede_atacar():
            return False
        self.carga = c.CARGA
        self.eventos.append("carga")
        return True

    # ---------- el paso del tiempo ----------

    def velocidad(self):
        v = min(c.VELOCIDAD_MAX, c.VELOCIDAD + c.ACELERA * self.t)
        return v * 0.45 if self.freno > 0 else v

    def actualizar(self, dt):
        if self.estado in ("victoria", "derrota"):
            return
        if self.estado == "cartel":             # pausa que explica el final
            self.cartel -= dt
            if self.cartel <= 0:
                self.estado = "duelo"
            return
        self.t += dt
        if self.estado == "intro" and self.t >= c.FIN_INTRO:
            self.estado = "carrera"
        for reloj in self.RELOJES:
            setattr(self, reloj, max(0.0, getattr(self, reloj) - dt))
        self.ella.actualizar(dt)
        self.tigre.actualizar(dt)
        if not self.dos_jugadores:
            self._tigre_automatico(dt)
        if self.estado in ("intro", "carrera"):
            self._aparecer()
            self._avanzar(dt)
        if self.estado == "carrera" and self.recorrido >= c.META:
            self._llegar_a_la_torre()
        if self.estado in ("carrera", "duelo"):
            self._lanzarse(dt)
        if self.estado == "duelo":
            self._voltear(dt)

    def _aparecer(self):
        if self.t < self.proxima_fila:
            return
        nivel = min(2, int(self.progreso() * 3))
        fila = self.azar.choice([f for f in c.FILAS[nivel] if f != self.ultima_fila])
        self.ultima_fila = fila
        self.cosas += [Cosa(tipo, k) for k, tipo in zip(CARRILES, fila) if tipo]
        self.proxima_fila = self.t + max(c.CADA_FILA_MIN, c.CADA_FILA - 0.012 * self.t)

    def z_tigre(self):
        """Mientras menos vidas le quedan a ella, mas cerca corre. Mareado, se atrasa."""
        cerca = 1 - self.vidas / c.VIDAS
        z = c.Z_TIGRE_LEJOS + (c.Z_TIGRE_CERCA - c.Z_TIGRE_LEJOS) * cerca
        return z - 1.0 * min(1.0, self.mareo * 2)

    def _avanzar(self, dt):
        paso = self.velocidad() * dt
        if self.estado == "carrera":
            self.recorrido += paso
        for cosa in list(self.cosas):
            cosa.z -= paso
            if cosa.z <= 0 and not cosa.paso_ella:
                cosa.paso_ella = True
                if self.ella.choca_con(cosa):
                    self.cosas.remove(cosa)
                    self._golpear("choque")
                    continue
            if cosa.z <= self.z_tigre():
                self.cosas.remove(cosa)
                if self.tigre.choca_con(cosa) and self.mareo <= 0:
                    self.mareo, self.carga = c.MAREO, 0.0
                    self.eventos.append("tigre_choque")

    def _llegar_a_la_torre(self):
        self.cosas.clear()
        self.carga = self.mareo = 0.0
        self.recarga = self.recarga_total = 1.0
        self.volteando = False
        self.tiempo_duelo = c.TIEMPO_DUELO
        self.estado, self.cartel = "cartel", c.DURA_CARTEL
        self.eventos.append("torre")

    def _golpear(self, como):
        """Cada choque o zarpazo le quita una vida."""
        if self.invulnerable > 0:
            return False
        self.invulnerable, self.giro = c.INVULNERABLE, 0.0
        if como == "choque":
            self.freno = c.FRENO
        self.vidas -= 1
        self.eventos.append(como)
        if self.vidas <= 0:
            self._terminar("derrota")
        return True

    def _lanzarse(self, dt):
        if self.carga <= 0:
            return
        self.carga -= dt
        if self.carga > 0:
            return
        self.golpe_visible = 0.25
        # Saltar esquiva el zarpazo: asi siempre hay salida, aunque los otros carriles esten tapados
        acerto = (self.tigre.carril == self.ella.carril and not self.ella.en_el_aire()
                  and self._golpear("zarpazo"))
        self.recarga = self.recarga_total = c.RECARGA + (0 if acerto else c.RECARGA_SI_FALLA)
        if not acerto:
            self.eventos.append("fallo")

    def _voltear(self, dt):
        self.tiempo_duelo -= dt
        if self.volteando and self.ella.salto <= 0 and self.invulnerable <= 0:     # tras un golpe se asusta y no gira
            self.giro += dt
            if self.giro >= c.DURA_VOLTEAR:
                self._terminar("victoria")
        else:
            self.giro = 0.0
        if self.estado == "duelo" and self.tiempo_duelo <= 0:
            self._terminar("derrota")

    def _terminar(self, como):
        self.estado = como
        self.eventos.append(como)

    # ---------- el tigre cuando juega una sola persona ----------

    def _tigre_automatico(self, dt):
        self.ia_espera -= dt
        if self.ia_espera > 0:
            return
        self.ia_espera = self.azar.uniform(*c.IA_REFLEJO)
        decidir_tigre(self)


def decidir_tigre(p):
    """Lo mismo que piensa una persona: primero no chocar, luego perseguirla y lanzarse."""
    yo = p.tigre.carril
    vienen = [x for x in p.cosas if x.z < p.velocidad() * 0.75]
    primera = min((x.z for x in vienen), default=0)
    vienen = [x for x in vienen if x.z < primera + 10]      # solo la fila mas cercana
    malos = {x.carril for x in vienen}
    altos = {x.carril for x in vienen if x.tipo not in c.BAJOS}
    if yo in altos:
        libres = [k for k in CARRILES if k not in altos]
        meta = min(libres, key=lambda k: (k in malos, abs(k - yo)))
        return p.mover_tigre(1 if meta > yo else -1)
    if any(x.carril == yo and x.z < p.velocidad() * 0.28 for x in vienen):
        return p.saltar_tigre()
    if yo == p.ella.carril:
        return p.atacar()
    paso = 1 if p.ella.carril > yo else -1
    if yo + paso not in malos:
        p.mover_tigre(paso)
