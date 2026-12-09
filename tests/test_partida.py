import config as c
from partida import Cosa, Partida
from robots import DT, RobotElla, RobotTigre, jugar


def en_carrera(voces=3, **cambios):
    p = Partida(dos_jugadores=True, semilla=1)
    p.estado, p.t, p.voces, p.proxima_fila = "carrera", 60.0, voces, 9999
    for nombre, valor in cambios.items():
        setattr(p, nombre, valor)
    return p


def pasar(p, segundos):
    for _ in range(round(segundos / DT)):
        p.actualizar(DT)


def poner(p, tipo, carril=0, segundos=0.2):
    cosa = Cosa(tipo, carril)
    cosa.z = p.velocidad() * segundos
    p.cosas.append(cosa)


def test_el_tigre_no_gana_sin_las_tres_voces():
    for semilla in range(30):
        p = jugar(semilla=semilla)
        assert p.estado == "victoria" or p.voces == 3


def test_la_carrera_por_el_chismoso():
    # (carril de ella, carril del tigre, voces al final)
    for ella, tigre, voces in ((0, 0, 1), (0, 1, 1), (1, 0, 2)):
        p = en_carrera(voces=1)
        p.ella.carril, p.tigre.carril = ella, tigre
        poner(p, "chismoso", 0, segundos=0.2)
        pasar(p, 0.8)
        assert p.voces == voces


def test_la_primera_voz_grita_sola():
    p = Partida(semilla=1)
    pasar(p, c.PRIMERA_VOZ + 0.1)
    assert p.voces == 1


def test_si_el_rumor_no_llega_a_tres_gana_ella():
    p = en_carrera(voces=2, tiempo=0.5)
    pasar(p, 0.6)
    assert p.estado == "victoria"


def test_siempre_hay_salida_en_cada_fila():
    for nivel in c.FILAS:
        for fila in nivel:
            assert any(tipo is None or tipo in c.BAJOS for tipo in fila)


def test_no_se_puede_saltar_apenas_se_cae():
    p = en_carrera()
    p.saltar()
    pasar(p, c.DURA_SALTO + 0.05)
    p.saltar()
    assert p.ella.salto == 0
    pasar(p, c.ATERRIZAJE)
    p.saltar()
    assert p.ella.salto > 0


def test_cada_golpe_quita_una_vida_hasta_perder():
    p = en_carrera()
    for quedan in range(c.VIDAS - 1, -1, -1):
        p.invulnerable = 0
        p._golpear("choque")
        assert p.vidas == quedan
    assert p.estado == "derrota"


def test_el_tigre_tambien_choca_y_se_marea():
    for salta in (False, True):
        p = en_carrera()
        p.ella.carril = 1
        poner(p, "barricada")
        if salta:
            p.saltar_tigre()
        pasar(p, 0.45)
        assert (p.mareo > 0) != salta
        if not salta:
            assert not p.atacar(), "mareado no ataca"


def test_zarpazo_pega_solo_en_su_carril():
    for carril, pega in ((0, True), (1, False)):
        p = en_carrera()
        p.tigre.carril = carril
        assert p.atacar()
        pasar(p, c.CARGA + 0.05)
        assert ("zarpazo" in p.eventos) == pega
        assert not p.atacar(), "debe recargar"


def test_saltar_esquiva_el_zarpazo_y_el_rugido():
    for ruge, carga in ((False, c.CARGA), (True, c.CARGA_RUGIDO)):
        p = en_carrera(rugido_listo=ruge)
        p.atacar()
        pasar(p, carga - 0.25)
        p.saltar()
        pasar(p, 0.3)
        assert "zarpazo" not in p.eventos and p.vidas == c.VIDAS


def test_poderes_del_tigre():
    for tipo in c.PODERES_TIGRE:
        for carril_ella, es_suyo in ((1, True), (0, False)):
            p = en_carrera()
            p.ella.carril = carril_ella
            poner(p, tipo)
            pasar(p, 0.5)
            assert (tipo in p.eventos) == es_suyo and ("quitado" in p.eventos) != es_suyo


def test_poderes_de_ella():
    p = en_carrera(vidas=2)
    poner(p, "corazon")
    pasar(p, 0.3)
    assert p.vidas == 3
    poner(p, "testigo")
    pasar(p, 0.3)
    assert p.voces == 2
    poner(p, "tapones")
    pasar(p, 0.3)
    p.ella.carril = 1
    poner(p, "chismoso")
    pasar(p, 0.8)
    assert p.voces == 2 and not p.tapones


def test_voltear_sin_pruebas_no_gana():
    p = en_carrera()
    p.voltear(True)
    pasar(p, 2)
    assert p.estado == "carrera" and "no_voltees" in p.eventos


def test_duelo_final():
    for ataca, estado in ((False, "victoria"), (True, "carrera")):
        p = en_carrera(pruebas=2)
        poner(p, "prueba")
        pasar(p, 0.3)
        assert p.estado == "cartel"
        pasar(p, c.DURA_CARTEL)
        p.recarga = 0
        p.voltear(True)
        pasar(p, 0.4)
        if ataca:
            p.atacar()
        pasar(p, 0.55)
        assert p.estado == estado


def test_si_se_acaba_el_tiempo_gana_el_tigre():
    p = en_carrera(tiempo=0.5)
    pasar(p, 0.6)
    assert p.estado == "derrota"


def test_las_partidas_terminan_a_tiempo():
    for s in range(60):
        assert jugar(RobotElla(0.2, s), RobotTigre(0.4, s), s).t < 125
