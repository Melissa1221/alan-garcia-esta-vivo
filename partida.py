"""Las reglas del juego. No usa pygame, asi se puede probar sola."""

import random

import config as c
import poderes

CARRILES = (-1, 0, 1)


class Caja:
    """Caja de colision: x en carriles, z en profundidad, y = altura de la base (0 es el piso)."""

    def __init__(self, x, z, ancho, fondo, alto, y=0.0):
        self.x, self.z, self.y = x, z, y
        self.ancho, self.fondo, self.alto = ancho, fondo, alto

    def choca(self, otra):
        """Dos cajas se tocan si se superponen en los tres ejes a la vez."""
        return (abs(self.x - otra.x) * 2 < self.ancho + otra.ancho
                and abs(self.z - otra.z) * 2 < self.fondo + otra.fondo
                and self.y < otra.y + otra.alto and otra.y < self.y + self.alto)


class Cosa:
    """Obstaculo o potenciador en la pista."""

    def __init__(self, tipo, carril, pintura=None):
        self.tipo, self.carril, self.z = tipo, carril, float(c.Z_APARECE)
        self.paso_ella = self.paso_tigre = False
        self.pito = False               # el tren pita otra vez cuando ya esta cerca
        self.pintura = pintura          # solo los trenes
        self.rapidez = None             # propia (el cono que patea Alan); si no, avanza con la pista

    def caja(self):
        if self.tipo == "tren":                 # z es su frente: la caja va del frente a la cola
            ancho, alto = c.CAJA_TREN
            return Caja(self.carril, self.z + c.LARGO_TREN / 2, ancho, c.LARGO_TREN, alto)
        return Caja(self.carril, self.z, *c.CAJAS.get(self.tipo, c.CAJA_PREMIO))


class Corredor:
    """Lo que comparten ella y el tigre."""

    def __init__(self):
        self.carril = 0
        self.x = 0.0            # posicion visible, se desliza hacia el carril
        self.salto = 0.0        # segundos que le quedan en el aire
        self.descanso = 0.0     # segundos para poder saltar otra vez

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

    def caja(self, z):
        """Su caja donde se ve (x), no en el carril al que va; en el aire sube."""
        y = c.ALTURA_SALTO if self.en_el_aire() else 0.0
        return Caja(self.x, z, *c.CUERPO, y)

    def toca(self, cosa):
        """Se revisa en el cuadro en que la cosa cruza su posicion: a 80 de velocidad avanza
        mas de una caja por cuadro, asi que se le pone a su misma profundidad."""
        return self.caja(cosa.z).choca(cosa.caja())

    def actualizar(self, dt):
        self.salto = max(0.0, self.salto - dt)
        self.descanso = max(0.0, self.descanso - dt)
        paso, falta = dt / c.TIEMPO_CARRIL, self.carril - self.x
        self.x = float(self.carril) if abs(falta) <= paso else self.x + (paso if falta > 0 else -paso)


class Partida:
    RELOJES = ("invulnerable", "freno", "recarga", "mareo", "golpe_visible", "aviso_foto", "buffer_salto", "aviso_premio", "galope", "turbo",
               "patada", "empujon", "sin_patada", "pateando", "combi", "baile", "baile_alan", "billetes")

    def __init__(self, dos_jugadores=False, semilla=None):
        self.azar = random.Random(semilla)
        self.dos_jugadores = dos_jugadores
        self.estado = "intro"           # intro, carrera, entrando, duda, torre, victoria, derrota
        self.t = 0.0
        self.recorrido = 0.0            # cuanto avanzo hacia la torre
        self.eventos = []               # lo que acaba de pasar; main los consume para sonido y efectos
        self.cosas = []
        self.ella, self.tigre = Corredor(), Corredor()
        for reloj in self.RELOJES:
            setattr(self, reloj, 0.0)
        self.vidas = c.VIDAS
        self.gritos = 0                 # personas que ya gritaron (0 a 3)
        self.voces = 0                  # gritos que el tigre conserva: "¡es mentira!" le quita uno
        self.escudo = self.lluvia = False  # lluvia: el proximo tanque cae en los 3 carriles
        self.carga = 0.0                # > 0 mientras el tigre se prepara para lanzarse
        self.rugiendo = False           # este zarpazo cae en los 3 carriles
        self.objetivo = 0               # carril donde caera el zarpazo
        self.recarga_total = 1.0
        self.miradas = self.sustos = 0
        self.bloqueo = self.aviso = self.rugido = 0.0
        self.t_torre = self.duda = self.t_mirada = self.entrada = 0.0
        self.proximo_rugido = 0.0
        self.como_perdio = ""           # "vidas", "sustos" o "tiempo"
        self.proxima_fila = c.FIN_INTRO
        self.proximo_tren = 0.0
        self.ultima_fila = None
        self.premios = list(c.PRIMEROS_PREMIOS)
        self.proximo_premio = self.premios[0][0]
        self.ultimo_premio = None
        self.castillo = None            # cuando aparecio Castillo
        self.lanzo_lapices = False
        self.primer_tren = True         # el primero siempre es el tren Tomas
        self.hitstop = 0.0
        self.levanta_pierna = False     # Alan avisa que va a patear
        self.manos = {poderes.TU: poderes.Mano(), poderes.ALAN: poderes.Mano()}   # poder guardado de cada uno
        self.llantas = []
        self.proxima_caja = c.PRIMERA_CAJA
        self.golpes_por_tramo = [0] * 10   # golpes por decimo del camino, para la pantalla final
        self.ia_espera = 0.0

    def progreso(self):
        return min(1.0, self.recorrido / c.META)

    def mover(self, lado):
        if self.baile > 0:                      # el reggaeton de Alan te voltea las flechas
            lado = -lado
        if self.estado == "carrera" and self.ella.mover(lado):
            self.eventos.append("carril")

    def saltar(self):
        if self.estado != "carrera":
            return
        if self.ella.saltar():
            self.eventos.append("salto")
        else:
            self.buffer_salto = c.BUFFER_SALTO       # buffer: se cumple apenas pueda saltar

    def voltear(self):
        """ESPACIO toma una foto. En la carrera sale borrosa; en Bayovar cada una cuenta."""
        if poderes.usar(self, poderes.TU):      # ESPACIO usa tu poder si tienes uno listo
            return
        if self.estado == "carrera":
            self.aviso_foto = 0.9
            self.eventos.append("foto_borrosa")
        elif self.estado == "torre" and self.bloqueo <= 0:
            if self.rugido > 0:                 # mirar mientras ruge: susto, pierde una mirada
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
            if self.miradas >= self.miradas_necesarias():
                self._terminar("victoria")
            elif self.miradas == 1:             # desde la primera mirada el tigre puede rugir
                self.proximo_rugido = self.t_torre + 0.6

    def mover_tigre(self, lado):
        if self.estado == "carrera" and self.carga <= 0 and self.tigre.mover(lado):
            self.eventos.append("tigre_carril")

    def saltar_tigre(self):
        if self.estado == "carrera" and self.carga <= 0 and self.tigre.saltar():
            self.eventos.append("tigre_salto")

    def puede_atacar(self):
        return (self.estado == "carrera" and self.t >= c.SIN_ZARPAZOS and self.recarga <= 0
                and self.carga <= 0 and self.mareo <= 0 and self.baile_alan <= 0 and self.tigre.salto <= 0)

    def miradas_necesarias(self):
        """Hay que mirar una vez por cada voz que el tigre conserva."""
        return max(1, self.voces)

    def puede_rugir(self):
        return self.estado == "torre" and self.miradas >= 1 and self.aviso <= 0 and self.rugido <= 0 and self.recarga <= 0

    def rugir(self, aviso=c.AVISO_RUGIDO):
        """En la torre: inhala (aviso) y luego ruge."""
        if not self.puede_rugir():
            return False
        self.aviso = aviso
        self.eventos.append("inhala")
        return True

    def atacar(self, lado=0):
        """lado = 0 de frente, -1/1 en diagonal. En la torre, ruge."""
        if self.estado == "torre":
            return self.rugir(c.AVISO_RUGIDO_J2)
        if not self.puede_atacar():
            return False
        self.objetivo = max(-1, min(1, self.tigre.carril + lado))
        self.rugiendo, self.lluvia = self.lluvia, False
        self.carga = c.CARGA_RUGIDO if self.rugiendo else c.CARGA
        self.eventos.append("rugido" if self.rugiendo else "carga")
        return True

    def velocidad(self):
        v = min(c.VELOCIDAD_MAX, c.VELOCIDAD + c.ACELERA * self.t)
        if self.turbo > 0:
            v *= c.TURBO_VELOCIDAD
        if self.combi > 0:
            return v * c.COMBI_CORRE
        return v * 0.45 if self.freno > 0 else v

    def actualizar(self, dt):
        if self.estado in ("victoria", "derrota"):
            return
        if self.hitstop > 0:                    # hitstop: congela unos cuadros para que el golpe se sienta
            self.hitstop -= dt
            return
        if self.estado == "entrando":
            self.entrada -= dt
            self.recorrido += self.velocidad() * dt
            self.ella.actualizar(dt)
            self.tigre.actualizar(dt)
            if self.entrada <= 0:
                self.estado, self.duda = "duda", c.DURA_DUDA
            return
        if self.estado == "duda":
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
        if not self.dos_jugadores and self.baile_alan <= 0:       # bailando no decide nada
            self._tigre_automatico(dt)
        if self.estado in ("intro", "carrera"):
            self._aparecer()
            self._poner_tren()
            self._avanzar(dt)
            self._gritar()
            self._lapices()
            poderes.actualizar(self, dt)
        if self.estado == "carrera" and self.recorrido >= c.META:
            self._llegar_a_la_torre()
        if self.estado == "carrera":
            self._lanzarse(dt)
            self._patadita()

    def _aparecer(self):
        if self.t < self.proxima_fila or self.progreso() >= c.SIN_FILAS:
            return
        if self.t >= self.proxima_caja:         # una fila de cajas sorpresa en vez de obstaculos
            self.proxima_caja = self.t + c.CADA_CAJA
            self.proxima_fila = self.t + c.CADA_FILA_MIN
            self.cosas += [Cosa("caja", k) for k in CARRILES if k not in self.carriles_con_tren()]
            return
        nivel = min(2, int(self.progreso() * 3))
        fila = self.azar.choice([f for f in c.FILAS[nivel] if f != self.ultima_fila])
        self.ultima_fila = fila
        fila = self._con_salida(fila, self.carriles_con_tren())
        self.cosas += [Cosa(tipo, k) for k, tipo in zip(CARRILES, fila) if tipo]
        libres = [k for k, tipo in zip(CARRILES, fila) if tipo is None]
        if self.premios and self.t >= self.proximo_premio and libres:
            self._poner_premio(libres)
        # Dificultad dinamica: con pocas vidas, las filas vienen mas separadas
        alivio = 0.15 * max(0, 3 - self.vidas)
        self.proxima_fila = self.t + max(c.CADA_FILA_MIN, c.CADA_FILA - 0.012 * self.t) + alivio

    def carriles_con_tren(self):
        return {x.carril for x in self.cosas if x.tipo == "tren" and x.z + c.LARGO_TREN > -2}

    def _con_salida(self, fila, trenes):
        """Si un tren tapa un carril, la fila deja libre al menos uno de los otros."""
        fila = [None if k in trenes else tipo for k, tipo in zip(CARRILES, fila)]
        otros = [i for i, k in enumerate(CARRILES) if k not in trenes]
        if otros and all(fila[i] is not None and fila[i] not in c.BAJOS for i in otros):
            fila[self.azar.choice(otros)] = None
        return tuple(fila)

    def _poner_tren(self):
        if self.progreso() < c.TREN_DESDE or self.progreso() >= c.SIN_FILAS or self.t < self.proximo_tren:
            return
        self.proximo_tren = self.t + self.azar.uniform(*c.CADA_TREN)
        if self._mandar_tren(self.azar.choice(CARRILES)):
            self.eventos.append("tren")          # el que manda Alan ya trae su propio aviso

    def _mandar_tren(self, carril):
        """Un tren por ese carril. False si taparia la ultima salida."""
        trenes = self.carriles_con_tren() | {carril}
        if len(trenes) >= len(CARRILES) or carril in self.carriles_con_tren():
            return False
        # Las filas que ya vienen tambien deben dejar salida
        for z in {round(x.z, 2) for x in self.cosas if x.tipo in c.OBSTACULOS and x.tipo != "tren"}:
            fila = [next((x for x in self.cosas if x.carril == k and round(x.z, 2) == z and x.tipo != "tren"), None)
                    for k in CARRILES]
            nueva = self._con_salida([x.tipo if x else None for x in fila], trenes)
            for x, tipo in zip(fila, nueva):
                if x and tipo is None and x.tipo in c.OBSTACULOS:
                    self.cosas.remove(x)
        pintura = "tomas" if self.primer_tren else self.azar.choice(c.PINTURAS)
        self.primer_tren = False
        self.cosas.append(Cosa("tren", carril, pintura))
        return True

    def poner_pateado(self):
        """Cono que Alan patea hacia atras: rueda por tu carril, mas lento que la pista para que lo veas."""
        cono = Cosa("pateado", self.ella.carril)
        cono.z, cono.paso_tigre = self.z_tigre(), True
        cono.rapidez = cono.z / c.LLEGA_PATEADO
        self.pateando = 0.35                    # se le ve patear el cono
        self.cosas.append(cono)

    def _poner_premio(self, libres):
        """En el orden de PRIMEROS_PREMIOS; despues solo quedan las cajas sorpresa."""
        self.cosas.append(Cosa(self.premios.pop(0)[1], self.azar.choice(libres)))
        if self.premios:
            self.proximo_premio = self.premios[0][0]

    def _gritar(self):
        """Cada chismoso hace crecer a Alan; el cobrador ademas llama un tren y el vecino le pasa la lluvia de tanques."""
        while self.gritos < len(c.GRITOS) and self.progreso() >= c.GRITOS[self.gritos]:
            self.gritos += 1
            self.voces += 1
            self.hitstop = 0.35
            self.eventos.append("voz")
            if self.gritos == 2:
                self.proximo_tren = self.t
            elif self.gritos == 3:
                self.lluvia = True

    def _lapices(self):
        """Castillo aparece una sola vez y tira un lapiz por carril: hay que saltar."""
        if self.castillo is None:
            if self.progreso() >= c.CASTILLO:
                self.castillo = self.t
                self.eventos.append("castillo")
            return
        if self.lanzo_lapices or self.t < self.castillo + c.CASTILLO_LANZA:
            return
        self.lanzo_lapices = True
        self.eventos.append("lapices")
        fila = self._con_salida(("lapiz",) * len(CARRILES), self.carriles_con_tren())
        for k, tipo in zip(CARRILES, fila):
            if tipo:
                lapiz = Cosa(tipo, k)
                lapiz.z = c.Z_LAPIZ
                self.cosas.append(lapiz)

    def z_tigre(self):
        """Distancia a la que corre Alan: se aleja con cada vida perdida; mareado, te le acercas."""
        lejos = 1 - self.vidas / c.VIDAS
        z = c.Z_ALAN_CERCA + (c.Z_ALAN_LEJOS - c.Z_ALAN_CERCA) * lejos
        z += 6.0 * min(1.0, self.galope) - 4.0 * min(1.0, self.turbo)    # a caballo se aleja; con turbo te acercas
        z += 5.0 * min(1.0, self.empujon / 0.6)                              # la patadita te manda atras
        return z - 3.0 * min(1.0, self.mareo * 2)

    def _avanzar(self, dt):
        paso = self.velocidad() * dt
        if self.estado == "carrera":
            self.recorrido += paso
        for cosa in list(self.cosas):
            if cosa.tipo == "tren":
                self._avanzar_tren(cosa, dt)
                continue
            cosa.z -= cosa.rapidez * dt if cosa.rapidez else paso
            if cosa.z <= 0 and not cosa.paso_ella:
                cosa.paso_ella = True
                if cosa.tipo in c.PREMIOS + ("caja",):
                    if self.ella.toca(cosa):
                        self.cosas.remove(cosa)
                        self._agarrar(cosa.tipo)
                    continue
                if self.ella.toca(cosa):
                    self.cosas.remove(cosa)
                    self._golpear("choque")
                    continue
            if cosa.z <= self.z_tigre() and not cosa.paso_tigre:      # Alan va adelante: lo pasa primero
                cosa.paso_tigre = True
                self._toca_tigre(cosa)
            if cosa.z < -6 and cosa in self.cosas:
                self.cosas.remove(cosa)

    def _avanzar_tren(self, tren, dt):
        """El tren golpea a quien este en su carril mientras pasa, una sola vez."""
        tren.z -= (self.velocidad() + c.VELOCIDAD_TREN) * dt
        if not tren.pito and tren.z < 25:
            tren.pito = True
            self.eventos.append("pito")
        caja = tren.caja()
        if not tren.paso_ella and self.ella.caja(0).choca(caja):
            tren.paso_ella = True
            self._golpear("choque")
        if not tren.paso_tigre and self.tigre.caja(self.z_tigre()).choca(caja) and self.mareo <= 0:
            tren.paso_tigre = True
            self.mareo, self.carga = c.MAREO, 0.0
            self.eventos.append("tigre_choque")
        if tren.z + c.LARGO_TREN < -14:
            self.cosas.remove(tren)

    def _agarrar(self, tipo):
        if tipo == "caja":
            return poderes.agarrar_caja(self, poderes.TU)
        self.hitstop = c.HITSTOP
        if tipo == "corazon":
            self.vidas = min(c.VIDAS, self.vidas + 1)
        elif tipo == "escudo":
            self.escudo = True
        elif tipo == "mentira":
            self.voces = max(0, self.voces - 1)
            self.mareo, self.carga = c.MENTIRA, 0.0
        else:
            tipo = "quitado"                    # le quito el caballo a Alan
            self.turbo = c.TURBO
        self._avisar(tipo)
        self.eventos.append(tipo)

    def _avisar(self, tipo):
        """Frase corta arriba de la pantalla con lo que hace el potenciador."""
        self.ultimo_premio, self.aviso_premio = tipo, c.AVISO_PREMIO

    def _toca_tigre(self, cosa):
        if cosa.tipo in c.PARA_TIGRE and self.tigre.toca(cosa):
            self.galope = c.GALOPE
            self.cosas.remove(cosa)
            self._avisar("caballo")
            self.eventos.append("caballo")
        elif cosa.tipo == "caja" and self.tigre.toca(cosa):
            self.cosas.remove(cosa)
            poderes.agarrar_caja(self, poderes.ALAN)
        elif cosa.tipo in c.OBSTACULOS and self.galope <= 0 and self.tigre.toca(cosa) and self.mareo <= 0:
            self.mareo, self.carga = c.MAREO, 0.0
            self.eventos.append("tigre_choque")

    def _llegar_a_la_torre(self):
        self.cosas.clear()
        self.llantas.clear()
        self.carga = self.mareo = self.recarga = 0.0
        self.combi = self.baile = self.baile_alan = self.billetes = 0.0
        self.ella.carril, self.tigre.carril = 0, 1     # el tigre se abre para no taparla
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
        if self.combi > 0:                     # en combi te llevas todo por delante
            self.eventos.append("atropella")
            return False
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

    def _patadita(self):
        """Alan levanta la pierna (aviso) y, si sigues en su carril, te patea hacia atras."""
        mismo_carril = self.ella.carril == self.tigre.carril
        if self.levanta_pierna and self.patada <= 0:          # termino el aviso: patea
            self.levanta_pierna = False
            self.sin_patada = c.ENTRE_PATADAS
            self.pateando = 0.35                # la pierna se ve aunque la esquives
            if mismo_carril and self.ella.salto <= 0:
                self.empujon, self.freno, self.hitstop = c.EMPUJON, c.FRENO, c.HITSTOP
                self.eventos.append("patadita")
            return
        if (not self.levanta_pierna and self.sin_patada <= 0 and self.carga <= 0 and mismo_carril
                and self.z_tigre() < c.Z_PATADA):
            self.levanta_pierna, self.patada = True, c.AVISO_PATADA
            self.eventos.append("amaga")

    def _lanzarse(self, dt):
        if self.carga <= 0:
            return
        self.carga -= dt
        if self.carga > 0:
            return
        self.golpe_visible = 0.25
        # Saltar esquiva el zarpazo: siempre hay salida aunque los otros carriles esten tapados
        yo = self.ella.caja(0)
        acerto = any(yo.choca(t) for t in self.cajas_tanque(0)) and self._golpear("zarpazo")
        recarga = max(0.6, c.RECARGA - c.RECARGA_POR_VOZ * self.voces)
        if self.galope > 0:
            recarga /= 2
        self.recarga = self.recarga_total = recarga + (0 if acerto else c.RECARGA_SI_FALLA)
        self.rugiendo = False
        if not acerto:
            self.eventos.append("fallo")

    def cajas_tanque(self, z):
        """El tanque (o los tres de la lluvia) a la profundidad z."""
        carriles = CARRILES if self.rugiendo else (self.objetivo,)
        return [Caja(k, z, *c.CAJAS["tanque"]) for k in carriles]

    def _perder(self, como):
        self.como_perdio = como
        self._terminar("derrota")

    def _terminar(self, como):
        self.estado = como
        self.eventos.append(como)

    def _tigre_automatico(self, dt):
        self.ia_espera -= dt
        if self.ia_espera > 0:
            return
        self.ia_espera = self.azar.uniform(*c.IA_REFLEJO)
        decidir_tigre(self)


def decidir_tigre(p):
    """IA de Alan: no chocar, luego el caballo, ponerse en tu carril y tirar el tanque."""
    yo, zt = p.tigre.carril, p.z_tigre()
    vienen = [x for x in p.cosas if 0 < x.z - zt < p.velocidad() * 0.75]
    obstaculos = [x for x in vienen if x.tipo in c.OBSTACULOS]
    primera = min((x.z for x in obstaculos), default=0)
    obstaculos = [x for x in obstaculos if x.z < primera + 10]     # solo la fila mas cercana
    trenes = {x.carril for x in p.cosas if x.tipo == "tren" and x.z - zt < p.velocidad() and x.z + c.LARGO_TREN > zt}
    malos = {x.carril for x in obstaculos} | trenes
    altos = {x.carril for x in obstaculos if x.tipo not in c.BAJOS} | trenes
    if yo in altos:
        libres = [k for k in CARRILES if k not in altos]
        meta = min(libres, key=lambda k: (k in malos, abs(k - yo)))
        return p.mover_tigre(1 if meta > yo else -1)
    if any(x.carril == yo and x.z - zt < p.velocidad() * 0.28 for x in obstaculos):
        return p.saltar_tigre()
    caballo = [x for x in vienen if x.tipo in c.PARA_TIGRE]
    meta = caballo[0].carril if caballo else p.ella.carril
    if p.lluvia or (yo == meta and not caballo):
        return p.atacar()
    paso = 1 if meta > yo else -1
    if yo != meta and yo + paso not in malos:
        p.mover_tigre(paso)
