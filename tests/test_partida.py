import config as c
from partida import Cosa, Partida
from robots import DT, RobotElla, RobotTigre, jugar


def en_carrera(**cambios):
    p = Partida(dos_jugadores=True, semilla=1)
    p.estado, p.t, p.proxima_fila = "carrera", 20.0, 9999
    for nombre, valor in cambios.items():
        setattr(p, nombre, valor)
    return p


def en_la_torre():
    p = en_carrera(recorrido=c.META)
    pasar(p, DT)
    pasar(p, c.DURA_CARTEL + DT)
    return p


def pasar(p, segundos):
    for _ in range(round(segundos / DT)):
        p.actualizar(DT)


def poner(p, tipo, carril=0, segundos=0.2):
    cosa = Cosa(tipo, carril)
    cosa.z = p.velocidad() * segundos
    p.cosas.append(cosa)


def test_siempre_hay_salida_en_cada_fila():
    for nivel in c.FILAS:
        for fila in nivel:
            assert any(t is None or t in c.BAJOS for t in fila), fila


def test_no_se_puede_saltar_apenas_se_cae():
    p = en_carrera()
    p.saltar()
    pasar(p, c.DURA_SALTO + 0.05)
    p.saltar()
    assert p.ella.salto == 0
    pasar(p, c.ATERRIZAJE)
    p.saltar()
    assert p.ella.salto > 0


def test_el_camino_avanza_hasta_la_torre():
    p = en_carrera(recorrido=c.META - 1)
    pasar(p, 0.1)
    assert p.estado == "cartel" and "torre" in p.eventos
    pasar(p, c.DURA_CARTEL)
    assert p.estado == "duelo"


def test_cada_golpe_quita_una_vida_hasta_perder():
    p = en_carrera()
    for vida in range(c.VIDAS):
        poner(p, "caseta")
        pasar(p, c.INVULNERABLE + 0.3)
        assert p.vidas == c.VIDAS - vida - 1
    assert p.estado == "derrota"


def test_saltar_esquiva_lo_bajo_pero_no_la_caseta():
    p = en_carrera()
    poner(p, "sacos", segundos=0.3)
    p.saltar()
    pasar(p, 0.5)
    assert p.vidas == c.VIDAS
    p = en_carrera()
    poner(p, "caseta", segundos=0.3)
    p.saltar()
    pasar(p, 0.5)
    assert p.vidas == c.VIDAS - 1


def test_el_tigre_tambien_choca_y_se_marea():
    p = en_carrera()
    p.tigre.carril, p.ella.carril = 0, 1
    poner(p, "caseta", 0)
    pasar(p, 1.0)
    assert p.mareo > 0 and not p.puede_atacar()
    assert "tigre_choque" in p.eventos


def test_zarpazo_pega_solo_en_su_carril():
    p = en_carrera()
    p.tigre.carril, p.ella.carril = 1, 0
    assert p.atacar()
    pasar(p, c.CARGA + 0.05)
    assert p.vidas == c.VIDAS and "fallo" in p.eventos
    p = en_carrera()
    p.tigre.carril = p.ella.carril = 0
    p.atacar()
    pasar(p, c.CARGA + 0.05)
    assert p.vidas == c.VIDAS - 1


def test_saltar_esquiva_el_zarpazo():
    p = en_carrera()
    p.tigre.carril = p.ella.carril = 0
    p.atacar()
    pasar(p, c.CARGA - 0.15)
    p.saltar()
    pasar(p, 0.2)
    assert p.vidas == c.VIDAS


def test_voltear_antes_de_la_torre_no_sirve():
    p = en_carrera()
    p.voltear(True)
    pasar(p, c.DURA_VOLTEAR * 2)
    assert p.estado == "carrera" and "no_voltees" in p.eventos


def test_en_la_torre_voltear_gana():
    p = en_la_torre()
    p.tigre.carril, p.ella.carril = 1, 0
    p.voltear(True)
    pasar(p, c.DURA_VOLTEAR + 0.05)
    assert p.estado == "victoria"


def test_el_zarpazo_interrumpe_el_giro():
    p = en_la_torre()
    p.tigre.carril = p.ella.carril = 0
    p.recarga = 0
    p.voltear(True)
    p.atacar()
    pasar(p, c.CARGA + 0.05)
    assert p.giro == 0 and p.estado == "duelo"


def test_si_no_voltea_a_tiempo_gana_el_tigre():
    p = en_la_torre()
    pasar(p, c.TIEMPO_DUELO + 0.1)
    assert p.estado == "derrota"


def test_las_partidas_terminan_a_tiempo():
    for semilla in range(20):
        p = jugar(RobotElla(0.3, semilla), RobotTigre(0.3, semilla), semilla)
        assert p.estado in ("victoria", "derrota") and p.t < 120
