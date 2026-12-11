"""Poderes al estilo de las cajas sorpresa de los juegos de karts. No usa pygame.

Tus poderes son memes peruanos; los de Alan, memes suyos.
Agarrar una caja gira una ruleta; cada uno guarda un solo poder a la vez.
"""

import config as c

TU, ALAN = "tu", "alan"


class Mano:
    """El poder guardado de un corredor."""

    def __init__(self):
        self.poder = None
        self.ruleta = 0.0       # > 0: todavia gira y no se puede usar
        self.espera = 0.0       # solo Alan: cuanto la guarda antes de usarla

    def lista(self):
        return self.poder is not None and self.ruleta <= 0


class Llanta:
    """Llanta que sale rodando por tu carril hacia Alan."""

    def __init__(self, carril):
        self.carril, self.z = carril, 1.0


def pesos(p, quien):
    """Como en los karts: al que va perdiendo le tocan mejores poderes."""
    apuro = p.vidas <= 2
    if quien == TU:
        return {"combi": 3 if apuro else 1, "yape": 4 if apuro else 1, "gaaa": 2,
                "llanta": 2, "bebito": 2, "novayan": 2}
    return {"caballo": 2, "plata": 2, "patada": 3, "imbeciles": 1 if apuro else 2,
            "reggaeton": 1 if apuro else 2, "tren": 1 if apuro else 2}


def agarrar_caja(p, quien):
    """La caja siempre se rompe; si ya tenias un poder, no te da otro."""
    mano = p.manos[quien]
    p.eventos.append("caja" if quien == TU else "caja_alan")
    if mano.poder is not None:
        return
    tabla = pesos(p, quien)
    mano.poder = p.azar.choices(list(tabla), list(tabla.values()))[0]
    mano.ruleta = c.RULETA
    mano.espera = p.azar.uniform(*c.ALAN_GUARDA)


def usar(p, quien):
    """Gasta el poder guardado. False si no hay ninguno listo o ahora no serviria."""
    mano = p.manos[quien]
    if p.estado != "carrera" or not mano.lista():
        return False
    if not (_usar_tu if quien == TU else _usar_alan)(p, mano.poder):
        return False
    clave = f"{quien}_{mano.poder}"
    mano.poder = None
    p._avisar(clave)
    p.eventos.append(clave)
    return True


def _usar_tu(p, poder):
    if poder == "combi":
        p.combi = c.DURA_COMBI
    elif poder == "llanta":
        p.llantas.append(Llanta(p.ella.carril))
    elif poder == "gaaa":               # el grito limpia la via, menos los trenes
        p.cosas = [x for x in p.cosas if x.tipo not in c.OBSTACULOS]
        p.carga, p.rugiendo = 0.0, False
    elif poder == "yape":
        if p.vidas < c.VIDAS:
            p.vidas += 1
        else:
            p.escudo = True
    elif poder == "bebito":
        p.baile_alan, p.carga, p.rugiendo = c.DURA_BAILE_ALAN, 0.0, False
    elif poder == "novayan":            # Alan duda: pierde lo que tenia guardado
        p.manos[ALAN].poder, p.lluvia = None, False
        p.mareo, p.carga, p.rugiendo = c.MAREO_NOVAYAN, 0.0, False
    return True


def _usar_alan(p, poder):
    if p.progreso() >= c.SIN_FILAS:     # cerca de Bayovar ya no estorba
        return False
    if poder == "caballo":
        p.galope = c.GALOPE
    elif poder == "patada":
        p.poner_pateado()
    elif poder == "imbeciles":
        p.lluvia = True                 # el proximo tanque cae en los tres carriles
    elif poder == "plata":
        p.billetes = c.DURA_BILLETES
    elif poder == "reggaeton":
        p.baile = c.DURA_BAILE
    elif poder == "tren":
        return p._mandar_tren(p.ella.carril)
    return True


def actualizar(p, dt):
    for quien, mano in p.manos.items():
        if mano.ruleta > 0:
            mano.ruleta -= dt
            if mano.ruleta <= 0 and quien == TU:
                p.eventos.append("poder_listo")
    alan = p.manos[ALAN]
    if alan.lista():
        alan.espera -= dt
        # Un castigo a la vez: no te voltea los controles ni te tapa la vista si ya sufres otro
        if alan.espera <= 0 and max(p.baile, p.billetes, p.baile_alan, p.mareo) <= 0 and p.carga <= 0:
            usar(p, ALAN)
    _mover_llantas(p, dt)


def fondo(cosa):
    """Lo que ocupa una cosa a lo largo de la via."""
    return c.LARGO_TREN if cosa.tipo == "tren" else c.CAJAS.get(cosa.tipo, c.CAJA_PREMIO)[1]


def _mover_llantas(p, dt):
    from partida import Caja            # aqui y no arriba: partida.py importa este modulo
    for llanta in list(p.llantas):
        antes = llanta.z
        llanta.z += c.VELOCIDAD_LLANTA * dt
        estorbo = next((x for x in p.cosas if x.tipo in c.OBSTACULOS + ("tren",) and x.carril == llanta.carril
                        and x.z < llanta.z and x.z + fondo(x) > antes), None)
        llega = antes <= p.z_tigre() <= llanta.z
        if llega and p.tigre.caja(p.z_tigre()).choca(Caja(llanta.carril, p.z_tigre(), *c.CAJAS["cono"])) and p.galope <= 0:
            p.mareo, p.carga = c.MAREO_LLANTA, 0.0
            p.eventos.append("llanta_acierta")
            p.llantas.remove(llanta)
        elif estorbo:                   # se lleva lo que encuentre, pero un tren la para
            if estorbo.tipo != "tren":
                p.cosas.remove(estorbo)
            p.eventos.append("fallo")
            p.llantas.remove(llanta)
        elif llanta.z > c.Z_APARECE / 2:
            p.llantas.remove(llanta)
