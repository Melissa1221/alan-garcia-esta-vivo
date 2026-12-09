"""Las reglas del juego. No dibuja nada ni usa pygame, asi se puede probar sola."""

import random

import config as c

CARRILES = (-1, 0, 1)


class Cosa:
    """Algo que viene por la pista: un obstaculo, una prueba o un poder."""

    def __init__(self, tipo, carril):
        self.tipo, self.carril, self.z = tipo, carril, float(c.Z_APARECE)
        self.paso_ella = False
        self.x = float(carril)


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
        return (cosa.tipo in c.OBSTACULOS and cosa.carril == self.carril
                and not (cosa.tipo in c.BAJOS and self.en_el_aire()))

    def actualizar(self, dt):
        self.salto = max(0.0, self.salto - dt)
        self.descanso = max(0.0, self.descanso - dt)
        paso, falta = dt / c.TIEMPO_CARRIL, self.carril - self.x
        self.x = float(self.carril) if abs(falta) <= paso else self.x + (paso if falta > 0 else -paso)


class Partida:
    RELOJES = ("invulnerable", "freno", "recarga", "mareo", "garra", "golpe_visible", "aviso_no_voltees")

    def __init__(self, dos_jugadores=False, semilla=None):
        self.azar = random.Random(semilla)
        self.dos_jugadores = dos_jugadores
        self.estado = "intro"           # intro, carrera, cartel, victoria, derrota
        self.t = 0.0
        self.tiempo = c.TIEMPO
        self.eventos = []               # lo que acaba de pasar: para efectos y sonido
        self.cosas = []
        self.ella, self.tigre = Corredor(), Corredor()
        for reloj in self.RELOJES:
            setattr(self, reloj, 0.0)

        self.vidas = c.VIDAS
        self.voces, self.voz_hasta = 0, 0.0
        self.proximo_chismoso = c.PRIMER_CHISMOSO
        self.empezo_rumor = False
        self.pruebas = 0
        self.tapones = False
        self.volteando = False          # esta manteniendo ESPACIO
        self.giro = 0.0                 # cuanto lleva volteando
        self.cartel = 0.0

        self.carga = 0.0
        self.recarga_total = 1.0
        self.rugido_listo = self.rugiendo = False

        self.proxima_fila = c.FIN_INTRO + 0.3
        self.proxima_prueba = c.PRIMERA_PRUEBA
        self.proximo_poder = c.PRIMER_PODER
        self.n_poder = 0
        self.ultima_fila = None
        self.ia_espera = 0.0

    # ---------- jugador 1 ----------

    def mover(self, lado):
        if self.estado == "carrera" and not self._girando() and self.ella.mover(lado):
            self.eventos.append("carril")

    def saltar(self):
        if self.estado == "carrera" and not self._girando() and self.ella.saltar():
            self.eventos.append("salto")

    def voltear(self, apretado):
        """Con 3 pruebas, mantener ESPACIO la hace voltear. Mientras tanto no puede esquivar."""
        self.volteando = apretado
        if apretado and self.estado == "carrera" and self.pruebas < 3:
            self.aviso_no_voltees = 0.9
            self.eventos.append("no_voltees")

    def _girando(self):
        return self.volteando and self.pruebas == 3

    # ---------- jugador 2 ----------

    def mover_tigre(self, lado):
        if self.estado == "carrera" and self.carga <= 0 and self.tigre.mover(lado):
            self.eventos.append("tigre_carril")

    def saltar_tigre(self):
        if self.estado == "carrera" and self.carga <= 0 and self.tigre.saltar():
            self.eventos.append("tigre_salto")

    def puede_atacar(self):
        return (self.estado == "carrera" and self.voces > 0 and self.recarga <= 0
                and self.carga <= 0 and self.mareo <= 0 and self.tigre.salto <= 0)

    def atacar(self):
        """Zarpazo en su carril. Con el megafono, ruge y ataca los tres carriles."""
        if not self.puede_atacar():
            return False
        self.rugiendo, self.rugido_listo = self.rugido_listo, False
        self.carga = c.CARGA_RUGIDO if self.rugiendo else c.CARGA
        self.eventos.append("rugido" if self.rugiendo else "carga")
        return True

    # ---------- el paso del tiempo ----------

    def velocidad(self):
        v = min(c.VELOCIDAD_MAX, c.VELOCIDAD + c.ACELERA * self.t)
        return v * 0.45 if self.freno > 0 else v

    def actualizar(self, dt):
        if self.estado in ("victoria", "derrota"):
            return
        if self.estado == "cartel":
            self.cartel -= dt
            if self.cartel <= 0:
                self.estado = "carrera"
            return
        self.t += dt
        if self.voces == 0 and not self.empezo_rumor and self.t >= c.PRIMERA_VOZ:
            self.empezo_rumor = True        # alguien grita primero: asi empieza todo rumor
            self._sumar_voz()
        if self.estado == "intro":
            if self.t >= c.FIN_INTRO:
                self.estado = "carrera"
            return

        for reloj in self.RELOJES:
            setattr(self, reloj, max(0.0, getattr(self, reloj) - dt))
        self.ella.actualizar(dt)
        self.tigre.actualizar(dt)
        if not self.dos_jugadores:
            self._tigre_automatico(dt)
        self._aparecer()
        self._avanzar(dt)
        if self.estado == "carrera":
            self._zarpazo(dt)
        if self.estado == "carrera":
            self._voltear(dt)
        self.tiempo -= dt
        if self.tiempo <= 0 and self.estado == "carrera":
            self.tiempo = 0.0
            if self.voces == 3:
                self._perder()
            else:                       # el rumor no llego a tres personas
                self.estado = "victoria"
                self.eventos.append("victoria")

    def _aparecer(self):
        if self.pruebas == 3 or self.t < self.proxima_fila:     # en el duelo no sale nada mas
            return
        if self.t >= self.proxima_prueba and (self.pruebas < 2 or self.t >= c.T_TERCERA_PRUEBA):
            lejos = [k for k in CARRILES if k != self.tigre.carril]
            self.cosas.append(Cosa("prueba", self.azar.choice(lejos)))
            self.proxima_prueba = self.t + c.CADA_PRUEBA
        elif self.voces < 3 and self.t >= self.proximo_chismoso:
            # Llegan dos chismosos a la vez: ella solo alcanza a desmentir a uno
            for carril in self.azar.sample(CARRILES, c.CHISMOSOS_JUNTOS):
                self.cosas.append(Cosa("chismoso", carril))
            self.proximo_chismoso = self.t + c.CADA_CHISMOSO
        elif self.t >= self.proximo_poder:
            self._poner_poder()
        else:
            nivel = max(0, self.voces - 1)
            fila = self.azar.choice([f for f in c.FILAS[nivel] if f != self.ultima_fila])
            self.ultima_fila = fila
            self.cosas += [Cosa(tipo, k) for k, tipo in zip(CARRILES, fila) if tipo]
        self.proxima_fila = self.t + max(c.CADA_FILA_MIN, c.CADA_FILA - 0.011 * self.t)

    def _poner_poder(self):
        """Salen dos a la vez, uno para cada quien: hay que elegir carril."""
        carril_ella, carril_tigre = self.azar.sample(CARRILES, 2)
        self.cosas.append(Cosa(c.PODERES_ELLA[self.n_poder % len(c.PODERES_ELLA)], carril_ella))
        self.cosas.append(Cosa(c.PODERES_TIGRE[self.n_poder % len(c.PODERES_TIGRE)], carril_tigre))
        self.n_poder += 1
        self.proximo_poder = self.t + c.CADA_PODER

    def z_tigre(self):
        """Mientras menos vidas le quedan a ella, mas cerca corre. Mareado, se atrasa."""
        cerca = 1 - self.vidas / c.VIDAS
        z = c.Z_TIGRE_LEJOS + (c.Z_TIGRE_CERCA - c.Z_TIGRE_LEJOS) * cerca
        return z - 1.0 * min(1.0, self.mareo * 2)

    def _avanzar(self, dt):
        paso = self.velocidad() * dt
        for cosa in list(self.cosas):
            cosa.z -= paso
            if cosa.z <= 0 and not cosa.paso_ella:
                cosa.paso_ella = True
                if self._toca_ella(cosa):
                    self.cosas.remove(cosa)
                    if self.estado != "carrera":
                        return
                    continue
            if cosa.z <= self.z_tigre():
                self.cosas.remove(cosa)
                self._toca_tigre(cosa)

    def _sumar_voz(self):
        if self.tapones:                # no escucho el chisme
            self.tapones = False
            self.eventos.append("tapones_uso")
            return
        self.voces += 1
        self.voz_hasta = self.t + c.DURA_VOZ
        self.eventos.append("voz")

    def _toca_ella(self, cosa):
        """Devuelve True si la cosa desaparece al tocarla."""
        if cosa.carril != self.ella.carril:
            return False
        if cosa.tipo in c.OBSTACULOS:
            if self.ella.choca_con(cosa):
                self._golpear("choque")
                return True
            return False
        if cosa.tipo == "chismoso":             # llego primero: le dice la verdad
            self.eventos.append("desmentido")
            return True
        if cosa.tipo == "prueba":
            self.pruebas += 1
            if self.pruebas == 3:
                self._empezar_duelo(cosa)
        elif cosa.tipo == "testigo":           # alguien que vio todo: el rumor pierde una voz
            self.voces = max(0, self.voces - 1)
            self.carga = 0.0
        elif cosa.tipo == "tapones":
            self.tapones = True
        elif cosa.tipo == "corazon":
            self.vidas = min(c.VIDAS, self.vidas + 1)
        self.eventos.append("quitado" if cosa.tipo in c.PODERES_TIGRE else cosa.tipo)
        return True

    def _toca_tigre(self, cosa):
        if cosa.tipo == "chismoso":             # ella no lo desmintio y el tigre lo alcanzo
            if cosa.carril == self.tigre.carril and self.voces < 3:
                self._sumar_voz()
            return
        if self.tigre.choca_con(cosa):
            if self.mareo <= 0:
                self.mareo, self.carga = c.MAREO, 0.0
                self.eventos.append("tigre_choque")
        elif cosa.carril == self.tigre.carril and cosa.tipo in c.PODERES_TIGRE:
            if cosa.tipo == "megafono":
                self.rugido_listo = True
            else:
                self.garra, self.recarga = c.DURA_GARRA, 0.0
            self.eventos.append(cosa.tipo)

    def _empezar_duelo(self, cosa):
        self.cosas = [cosa]
        self.carga = self.mareo = 0.0
        self.recarga = self.recarga_total = 1.0
        self.volteando = False
        self.tiempo = max(self.tiempo, c.TIEMPO_DUELO)
        self.estado, self.cartel = "cartel", c.DURA_CARTEL

    def _golpear(self, como):
        """Cada choque o susto le quita un punto de valor (un corazon)."""
        if self.invulnerable > 0:
            return False
        self.invulnerable, self.giro = c.INVULNERABLE, 0.0
        if como == "choque":
            self.freno = c.FRENO
        self.eventos.append(como)
        # Sin las tres voces el tigre no es creible: el ultimo corazon no se pierde
        if self.vidas > 1 or self.voces == 3:
            self.vidas -= 1
        if self.vidas == 0:
            self._perder()
        return True

    def _zarpazo(self, dt):
        if self.carga <= 0:
            return
        self.carga -= dt
        if self.carga > 0:
            return
        self.golpe_visible = 0.25
        # Saltar esquiva el zarpazo: asi siempre hay salida, aunque los otros carriles esten tapados
        alcanza = self.rugiendo or self.tigre.carril == self.ella.carril
        acerto = alcanza and not self.ella.en_el_aire() and self._golpear("zarpazo")
        self.recarga = c.RECARGA.get(self.voces, c.RECARGA[1]) + (0 if acerto else c.RECARGA_SI_FALLA)
        if self.garra > 0:
            self.recarga *= 0.5
        self.recarga_total = self.recarga
        if not acerto:
            self.eventos.append("fallo")

    def _perder(self):
        self.estado = "derrota"
        self.eventos.append("derrota")

    def _voltear(self, dt):
        if self._girando() and self.ella.salto <= 0:
            self.giro += dt
            if self.giro >= c.DURA_VOLTEAR:
                self.estado = "victoria"
                self.eventos.append("victoria")
        else:
            self.giro = 0.0

    # ---------- el tigre cuando juega una sola persona ----------

    def _tigre_automatico(self, dt):
        self.ia_espera -= dt
        if self.ia_espera > 0:
            return
        self.ia_espera = self.azar.uniform(*c.IA_REFLEJO)
        decidir_tigre(self)


def decidir_tigre(p):
    """Lo mismo que piensa una persona: primero no chocar, luego perseguir."""
    yo = p.tigre.carril
    vista = p.velocidad() * 0.75
    vienen = [x for x in p.cosas if x.z < vista]
    primera = min((x.z for x in vienen), default=0)
    vienen = [x for x in vienen if x.z < primera + 10]      # solo la fila mas cercana
    malos = {x.carril for x in vienen if x.tipo in c.OBSTACULOS}
    altos = {x.carril for x in vienen if x.tipo in c.OBSTACULOS and x.tipo not in c.BAJOS}
    if yo in altos:
        libres = [k for k in CARRILES if k not in altos]
        meta = min(libres, key=lambda k: (k in malos, abs(k - yo)))
        return p.mover_tigre(1 if meta > yo else -1)
    if any(x.carril == yo and x.tipo in c.BAJOS and x.z < p.velocidad() * 0.28 for x in vienen):
        return p.saltar_tigre()
    if p.rugido_listo or yo == p.ella.carril:
        return p.atacar()
    poderes = [x.carril for x in vienen if x.tipo in c.PODERES_TIGRE
               or (x.tipo == "chismoso" and x.carril != p.ella.carril)]
    meta = poderes[0] if poderes else p.ella.carril
    paso = 1 if meta > yo else -1
    if meta != yo and yo + paso not in malos:
        p.mover_tigre(paso)
