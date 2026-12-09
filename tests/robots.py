"""Jugadores simulados para medir la dificultad. `reflejo` = segundos que tardan en reaccionar."""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as c
from partida import CARRILES, Partida, decidir_tigre

DT = 1 / 60


class RobotElla:
    def __init__(self, reflejo, semilla=0):
        self.reflejo, self.azar, self.espera = reflejo, random.Random(semilla), 0.0

    def __call__(self, p):
        self.espera -= DT
        if self.espera > 0:
            return
        self.espera = self.azar.uniform(0.6, 1.4) * self.reflejo
        yo = p.ella.carril
        if p.pruebas == 3:
            if p.carga > 0 and p.tigre.carril == yo and not p.rugiendo:
                p.voltear(False)
                p.mover(-1 if yo > 0 else 1)
            elif p.rugiendo and p.carga > 0:
                p.voltear(False)
                p.saltar()
            else:
                p.voltear(p.recarga > 0.4 or p.tigre.carril != yo)
            return
        ven = [x for x in p.cosas if 0 < x.z < p.velocidad() * 0.9]
        peligro = {k: 0.0 for k in CARRILES}
        for x in ven:
            if x.tipo in c.OBSTACULOS:
                peligro[x.carril] += 2 if x.tipo in c.BAJOS else 6
            elif x.tipo == "chismoso":
                peligro[x.carril] -= 4
            else:
                peligro[x.carril] -= 2 if x.tipo in c.PODERES_TIGRE else 5
        if p.carga > 0 and not p.rugiendo:
            peligro[p.tigre.carril] += 7
        peligro[p.tigre.carril] += 1
        meta = min(CARRILES, key=lambda k: (peligro[k] + abs(k - yo) * 0.5))
        if meta != yo:
            p.mover(1 if meta > yo else -1)
        yo = p.ella.carril
        pronto = [x for x in ven if x.carril == yo and x.tipo in c.BAJOS and x.z < p.velocidad() * 0.4]
        if pronto or (p.rugiendo and 0 < p.carga < 0.45):
            p.saltar()


class RobotTigre:
    def __init__(self, reflejo, semilla=0):
        self.reflejo, self.azar, self.espera = reflejo, random.Random(semilla + 999), 0.0

    def __call__(self, p):
        self.espera -= DT
        if self.espera > 0:
            return
        self.espera = self.azar.uniform(0.6, 1.4) * self.reflejo
        decidir_tigre(p)


def nada(p):
    pass


def jugar(ella=nada, tigre=None, semilla=0):
    p = Partida(dos_jugadores=tigre is not None, semilla=semilla)
    while p.estado not in ("victoria", "derrota"):
        assert p.t < 300, "la partida no termina"
        ella(p)
        if tigre:
            tigre(p)
        p.actualizar(DT)
    return p


if __name__ == "__main__":
    import statistics
    niveles = {"nueva": 0.45, "normal": 0.3, "buena": 0.18}
    for rival in (None, "nueva", "normal", "buena"):
        for nombre, reflejo in niveles.items():
            fin = [jugar(RobotElla(reflejo, s), RobotTigre(niveles[rival], s) if rival else None, s) for s in range(200)]
            gana = sum(p.estado == "victoria" for p in fin) / 2
            dura = sorted(p.t for p in fin)
            print(f"corre: {nombre:7} tigre: {rival or 'computadora':12} gana ella {gana:3.0f}%   "
                  f"dura {statistics.median(dura):3.0f} s (de {dura[0]:.0f} a {dura[-1]:.0f})")
