"""Las reglas del juego. No dibuja nada ni usa pygame, asi se puede probar sola.

Jugador 1 (la corredora): esquiva obstaculos y llega a la torre. Ahi tiene que voltear.
Jugador 2 (el tigre): corre detras, salta, choca igual que ella, y se lanza para alcanzarla.
En el camino, tres personas gritan "¡tigre!" y el tigre crece: la frase hecha regla.
"""

import random

import config as c

CARRILES = (-1, 0, 1)


class Cosa:
    """Un obstaculo o un potenciador que viene por la pista."""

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

    def alcanza(self, cosa):
        """Agarrar perdona: tambien cuenta si todavia se esta deslizando hacia ese carril."""
        return cosa.carril == self.carril or abs(cosa.carril - self.x) < 0.45

    def actualizar(self, dt):
        self.salto = max(0.0, self.salto - dt)
        self.descanso = max(0.0, self.descanso - dt)
        paso, falta = dt / c.TIEMPO_CARRIL, self.carril - self.x
        self.x = float(self.carril) if abs(falta) <= paso else self.x + (paso if falta > 0 else -paso)


class Partida:
    RELOJES = ("invulnerable", "freno", "recarga", "mareo", "golpe_visible", "aviso_no_voltees", "buffer_salto")

    def __init__(self, dos_jugadores=False, semilla=None, vistos=None):
        self.azar = random.Random(semilla)
        self.dos_jugadores = dos_jugadores
        self.estado = "intro"           # intro, carrera, entrando, duda, torre, victoria, derrota
        self.t = 0.0
        self.recorrido = 0.0            # cuanto avanzo hacia la torre
        self.eventos = []               # lo que acaba de pasar: para efectos y sonido
        self.cosas = []
        self.ella, self.tigre = Corredor(), Corredor()
        for reloj in self.RELOJES:
            setattr(self, reloj, 0.0)
        self.vidas = c.VIDAS
        self.voces = 0                  # cuantas personas ya gritaron "¡tigre!" (0 a 3)
        self.escudo = self.megafono = False
        self.carga = 0.0                # > 0 mientras el tigre se prepara para lanzarse
        self.rugiendo = False           # el zarpazo de ahora cae en los 3 carriles
        self.objetivo = 0               # carril donde va a caer el zarpazo
        self.recarga_total = 1.0
        # En la torre
        self.miradas = self.sustos = 0
        self.bloqueo = self.aviso = self.rugido = 0.0
        self.t_torre = self.duda = self.t_mirada = self.entrada = 0.0
        self.proximo_rugido = 0.0
        self.como_perdio = ""           # "vidas", "sustos" o "tiempo": cada derrota enseña algo distinto
        self.proxima_fila = c.FIN_INTRO
        self.ultima_fila = None
        self.premios = list(c.PRIMEROS_PREMIOS)
        self.proximo_premio = self.premios[0][0]
        # Potenciadores ya explicados. Viene de afuera para no repetir la explicacion al reintentar
        self.vistos = set() if vistos is None else vistos
        self.presentando, self.t_presenta = None, 0.0
        self.hitstop = 0.0
        self.golpes_por_tramo = [0] * 10   # para el resultado final: en que parte del camino le pegaron
        self.ia_espera = 0.0

    def progreso(self):
        return min(1.0, self.recorrido / c.META)

    # ---------- jugador 1 ----------

    def mover(self, lado):
        if self.estado == "carrera" and self.ella.mover(lado):
            self.eventos.append("carril")

    def saltar(self):
        if self.estado != "carrera":
            return
        if self.ella.saltar():
            self.eventos.append("salto")
        else:
            self.buffer_salto = c.BUFFER_SALTO       # lo recuerda por si puede saltar en un instante

    def voltear(self):
        """ESPACIO. En la carrera esta prohibido; en la torre cada toque es una mirada."""
        if self.estado == "carrera":
            self.aviso_no_voltees = 0.9
            self.eventos.append("no_voltees")
        elif self.estado == "torre" and self.bloqueo <= 0:
            if self.rugido > 0:                 # mirar justo cuando ruge: se asusta y vuelve a mirar al frente
                self.miradas = max(0, self.miradas - 1)
                self.sustos += 1
                self.bloqueo, self.hitstop = c.BLOQUEO_MIRADA, c.HITSTOP
                self.eventos.append("susto")
                if self.sustos >= c.SUSTOS:
                    self._perder("sustos")
                return
            self.miradas += 1
            self.bloqueo, self.t_mirada = c.BLOQUEO_MIRADA, self.t_torre
            self.eventos.append("mirada")
            if self.miradas >= c.MIRADAS:
                self._terminar("victoria")
            elif self.miradas == 1:             # la primera mirada es gratis; desde ahi el tigre ruge
                self.proximo_rugido = self.t_torre + 0.6

    # ---------- jugador 2 ----------

    def mover_tigre(self, lado):
        if self.estado == "carrera" and self.carga <= 0 and self.tigre.mover(lado):
            self.eventos.append("tigre_carril")

    def saltar_tigre(self):
        if self.estado == "carrera" and self.carga <= 0 and self.tigre.saltar():
            self.eventos.append("tigre_salto")

    def puede_atacar(self):
        return (self.estado == "carrera" and self.t >= c.SIN_ZARPAZOS and self.recarga <= 0
                and self.carga <= 0 and self.mareo <= 0 and self.tigre.salto <= 0)

    def puede_rugir(self):
        return self.estado == "torre" and self.miradas >= 1 and self.aviso <= 0 and self.rugido <= 0 and self.recarga <= 0

    def rugir(self, aviso=c.AVISO_RUGIDO):
        """En la torre el tigre ruge para que ella no se atreva a mirar. Antes inhala (aviso)."""
        if not self.puede_rugir():
            return False
        self.aviso = aviso
        self.eventos.append("inhala")
        return True

    def atacar(self, lado=0):
        """J2. S se lanza de frente; Q y E, en diagonal al carril de al lado. En la torre, ruge."""
        if self.estado == "torre":
            return self.rugir(c.AVISO_RUGIDO_J2)
        if not self.puede_atacar():
            return False
        self.objetivo = max(-1, min(1, self.tigre.carril + lado))
        self.rugiendo, self.megafono = self.megafono, False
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
        if self.hitstop > 0:                    # congelado breve que hace sentir el golpe
            self.hitstop -= dt
            return
        if self.t_presenta > 0:                 # explicando un potenciador nuevo
            self.t_presenta -= dt
            if self.t_presenta <= 0:
                self.presentando = None
            return
        if self.estado == "entrando":           # corre hasta la puerta y entra
            self.entrada -= dt
            self.recorrido += self.velocidad() * dt
            self.ella.actualizar(dt)
            self.tigre.actualizar(dt)
            if self.entrada <= 0:
                self.estado, self.duda = "duda", c.DURA_DUDA
            return
        if self.estado == "duda":               # todo se detiene: las tres voces vuelven a gritar
            self.duda -= dt
            if self.duda <= 0:
                self.estado = "torre"
            return
        if self.estado == "torre":
            return self._torre(dt)
        self.t += dt
        if self.estado == "intro" and self.t >= c.FIN_INTRO:
            self.estado = "carrera"
        for reloj in self.RELOJES:
            setattr(self, reloj, max(0.0, getattr(self, reloj) - dt))
        self.ella.actualizar(dt)
        self.tigre.actualizar(dt)
        if self.buffer_salto > 0 and self.ella.saltar():
            self.buffer_salto = 0.0
            self.eventos.append("salto")
        if not self.dos_jugadores:
            self._tigre_automatico(dt)
        if self.estado in ("intro", "carrera"):
            self._aparecer()
            self._avanzar(dt)
            self._gritar()
        if self.estado == "carrera" and self.recorrido >= c.META:
            self._llegar_a_la_torre()
        if self.estado == "carrera":
            self._lanzarse(dt)

    def _aparecer(self):
        if self.t < self.proxima_fila or self.progreso() >= c.SIN_FILAS:
            return
        nivel = min(2, int(self.progreso() * 3))
        fila = self.azar.choice([f for f in c.FILAS[nivel] if f != self.ultima_fila])
        self.ultima_fila = fila
        self.cosas += [Cosa(tipo, k) for k, tipo in zip(CARRILES, fila) if tipo]
        libres = [k for k, tipo in zip(CARRILES, fila) if tipo is None]
        if self.t >= self.proximo_premio and libres:
            self._poner_premio(libres)
        # Dificultad invisible: si le quedan pocas vidas, las filas vienen un poco mas separadas
        alivio = 0.15 * max(0, 3 - self.vidas)
        self.proxima_fila = self.t + max(c.CADA_FILA_MIN, c.CADA_FILA - 0.012 * self.t) + alivio

    def _poner_premio(self, libres):
        """Primero se presentan de a uno (en orden); despues salen al azar."""
        if self.premios:
            tipo = self.premios.pop(0)[1]
        else:           # con pocas vidas, el corazon sale mas seguido
            tipo = self.azar.choice(c.PREMIOS + ("corazon",) if self.vidas < 3 else c.PREMIOS)
        self.cosas.append(Cosa(tipo, self.azar.choice(libres)))
        self.proximo_premio = self.premios[0][0] if self.premios else self.t + c.CADA_PREMIO

    def _gritar(self):
        """Al pasar cada punto del camino, una persona grita "¡tigre!" y el tigre crece."""
        while self.voces < len(c.GRITOS) and self.progreso() >= c.GRITOS[self.voces]:
            self.voces += 1
            self.hitstop = 0.35
            self.eventos.append("voz")

    def z_tigre(self):
        """Mientras menos vidas le quedan a ella, mas cerca corre. Confundido, se atrasa."""
        cerca = 1 - self.vidas / c.VIDAS
        z = c.Z_TIGRE_LEJOS + (c.Z_TIGRE_CERCA - c.Z_TIGRE_LEJOS) * cerca
        return z - 1.0 * min(1.0, self.mareo * 2)

    def _avanzar(self, dt):
        paso = self.velocidad() * dt
        if self.estado == "carrera":
            self.recorrido += paso
        for cosa in list(self.cosas):
            cosa.z -= paso
            if cosa.tipo in c.PREMIOS and cosa.tipo not in self.vistos and cosa.z < c.PRESENTAR_A:
                self.vistos.add(cosa.tipo)
                self.presentando, self.t_presenta = cosa, c.PRESENTAR
                self.eventos.append("presentar")
            if cosa.z <= 0 and not cosa.paso_ella:
                cosa.paso_ella = True
                if cosa.tipo in c.PREMIOS:
                    if self.ella.alcanza(cosa):
                        self.cosas.remove(cosa)
                        self._agarrar(cosa.tipo)
                    continue
                if self.ella.choca_con(cosa):
                    self.cosas.remove(cosa)
                    self._golpear("choque")
                    continue
            if cosa.z <= self.z_tigre():
                self.cosas.remove(cosa)
                self._toca_tigre(cosa)

    def _agarrar(self, tipo):
        self.hitstop = c.HITSTOP
        if tipo == "corazon":
            self.vidas = min(c.VIDAS, self.vidas + 1)
        elif tipo == "escudo":
            self.escudo = True
        elif tipo == "mentira":                 # alguien desmiente el rumor: el tigre se achica
            self.voces = max(0, self.voces - 1)
            self.mareo, self.carga = c.MENTIRA, 0.0
        else:
            tipo = "quitado"                    # agarro lo del tigre: se lo quito
        self.eventos.append(tipo)

    def _toca_tigre(self, cosa):
        if cosa.tipo in c.PARA_TIGRE and self.tigre.alcanza(cosa):
            self.megafono = True
            self.eventos.append("megafono")
        elif cosa.tipo in c.OBSTACULOS and self.tigre.choca_con(cosa) and self.mareo <= 0:
            self.mareo, self.carga = c.MAREO, 0.0
            self.eventos.append("tigre_choque")

    def _llegar_a_la_torre(self):
        self.cosas.clear()
        self.carga = self.mareo = self.recarga = 0.0
        self.ella.carril, self.tigre.carril = 0, 1     # ella va a la puerta; el tigre se abre a un lado para que se la vea
        self.ella.salto = self.tigre.salto = 0.0
        self.estado, self.entrada = "entrando", c.DURA_ENTRADA
        self.eventos.append("torre")

    def _torre(self, dt):
        self.t_torre += dt
        for reloj in ("bloqueo", "recarga", "invulnerable"):
            setattr(self, reloj, max(0.0, getattr(self, reloj) - dt))
        if self.aviso > 0:
            self.aviso -= dt
            if self.aviso <= 0:
                self.rugido = c.DURA_RUGIDO
                self.eventos.append("rugido")
        elif self.rugido > 0:
            self.rugido -= dt
            if self.rugido <= 0:
                self.recarga = c.RECARGA_RUGIDO
        if not self.dos_jugadores and self.t_torre >= self.proximo_rugido and self.rugir():
            self.proximo_rugido = self.t_torre + c.AVISO_RUGIDO + c.DURA_RUGIDO + c.RECARGA_RUGIDO + self.azar.uniform(*c.CPU_RUGE)
        if self.estado == "torre" and self.t_torre >= c.TIEMPO_TORRE:
            self._perder("tiempo")

    def _golpear(self, como):
        """Cada choque o zarpazo le quita una vida, salvo que tenga escudo."""
        if self.invulnerable > 0:
            return False
        self.invulnerable, self.hitstop = c.INVULNERABLE, c.HITSTOP
        if self.escudo:
            self.escudo = False
            self.eventos.append("escudo_roto")
            return True
        if como == "choque":
            self.freno = c.FRENO
        self.vidas -= 1
        self.golpes_por_tramo[min(9, int(self.progreso() * 10))] += 1
        self.eventos.append(como)
        if self.vidas <= 0:
            self._perder("vidas")
        return True

    def _lanzarse(self, dt):
        if self.carga <= 0:
            return
        self.carga -= dt
        if self.carga > 0:
            return
        self.golpe_visible = 0.25
        # Saltar esquiva el zarpazo: asi siempre hay salida, aunque los otros carriles esten tapados
        en_su_carril = self.rugiendo or self.objetivo == self.ella.carril
        acerto = en_su_carril and not self.ella.en_el_aire() and self._golpear("zarpazo")
        recarga = max(0.6, c.RECARGA - c.RECARGA_POR_VOZ * self.voces)
        self.recarga = self.recarga_total = recarga + (0 if acerto else c.RECARGA_SI_FALLA)
        self.rugiendo = False
        if not acerto:
            self.eventos.append("fallo")

    def _perder(self, como):
        self.como_perdio = como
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
    """Lo mismo que piensa una persona: primero no chocar, luego el megafono, perseguirla y lanzarse."""
    yo = p.tigre.carril
    vienen = [x for x in p.cosas if x.z < p.velocidad() * 0.75]
    obstaculos = [x for x in vienen if x.tipo in c.OBSTACULOS]
    primera = min((x.z for x in obstaculos), default=0)
    obstaculos = [x for x in obstaculos if x.z < primera + 10]     # solo la fila mas cercana
    malos = {x.carril for x in obstaculos}
    altos = {x.carril for x in obstaculos if x.tipo not in c.BAJOS}
    if yo in altos:
        libres = [k for k in CARRILES if k not in altos]
        meta = min(libres, key=lambda k: (k in malos, abs(k - yo)))
        return p.mover_tigre(1 if meta > yo else -1)
    if any(x.carril == yo and x.z < p.velocidad() * 0.28 for x in obstaculos):
        return p.saltar_tigre()
    megafono = [x for x in vienen if x.tipo in c.PARA_TIGRE]
    meta = megafono[0].carril if megafono else p.ella.carril
    if p.megafono or (yo == meta and not megafono):
        return p.atacar()
    paso = 1 if meta > yo else -1
    if yo != meta and yo + paso not in malos:
        p.mover_tigre(paso)
