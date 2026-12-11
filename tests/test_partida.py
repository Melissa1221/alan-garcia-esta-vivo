import config as c
import poderes
from partida import Cosa, Partida
from robots import DT, RobotElla, RobotTigre, jugar


def en_carrera(**cambios):
    p = Partida(dos_jugadores=True, semilla=1)
    p.estado, p.t, p.proxima_fila, p.proximo_premio, p.proximo_tren = "carrera", 20.0, 9999, 9999, 9999
    for nombre, valor in cambios.items():
        setattr(p, nombre, valor)
    p.gritos = sum(p.progreso() >= g for g in c.GRITOS)     # los que ya habrian gritado en ese punto
    if "voces" not in cambios:
        p.voces = p.gritos
    return p


def en_la_torre(dos=True):
    p = en_carrera(recorrido=c.META)
    p.dos_jugadores = dos
    pasar(p, DT)
    pasar(p, c.DURA_ENTRADA + c.DURA_DUDA + 0.05)
    assert p.estado == "torre"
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


def test_cada_golpe_quita_una_vida_hasta_perder():
    p = en_carrera()
    for vida in range(c.VIDAS):
        poner(p, "poste")
        pasar(p, c.INVULNERABLE + 0.3)
        assert p.vidas == c.VIDAS - vida - 1
    assert p.estado == "derrota" and p.como_perdio == "vidas"


def test_saltar_esquiva_lo_bajo_pero_no_el_poste():
    p = en_carrera()
    poner(p, "carretilla", segundos=0.3)
    p.saltar()
    pasar(p, 0.5)
    assert p.vidas == c.VIDAS
    p = en_carrera()
    poner(p, "poste", segundos=0.3)
    p.saltar()
    pasar(p, 0.5)
    assert p.vidas == c.VIDAS - 1


def test_el_tigre_tambien_choca_y_se_marea():
    p = en_carrera()
    p.tigre.carril, p.ella.carril = 0, 1
    poner(p, "poste", 0)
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


def test_zarpazo_en_diagonal():
    p = en_carrera()
    p.tigre.carril, p.ella.carril = 0, 1
    assert p.atacar(1)
    p.tigre.carril = -1                 # aunque se mueva despues, cae donde apunto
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


def test_el_camino_avanza_hasta_la_torre_y_se_detiene_a_dudar():
    p = en_carrera(recorrido=c.META - 1)
    pasar(p, 0.1)
    assert p.estado == "entrando" and "torre" in p.eventos
    pasar(p, c.DURA_ENTRADA + 0.05)
    assert p.estado == "duda"
    p.voltear()
    assert p.miradas == 0          # mientras duda, todavia no puede mirar
    pasar(p, c.DURA_DUDA)
    assert p.estado == "torre"


def test_la_foto_en_la_carrera_sale_borrosa():
    p = en_carrera()
    p.voltear()
    assert p.estado == "carrera" and "foto_borrosa" in p.eventos


def test_tres_miradas_ganan():
    p = en_la_torre()
    for _ in range(p.miradas_necesarias()):
        p.voltear()
        pasar(p, c.BLOQUEO_MIRADA + DT)
    assert p.estado == "victoria"


def test_machacar_no_sirve():
    p = en_la_torre()
    p.voltear()
    p.voltear()
    assert p.miradas == 1


def test_el_tigre_no_ruge_antes_de_la_primera_mirada():
    p = en_la_torre()
    assert not p.rugir()
    p.voltear()
    assert p.rugir()


def test_mirar_durante_el_rugido_asusta():
    p = en_la_torre()
    p.voltear()
    pasar(p, c.BLOQUEO_MIRADA + DT)
    p.rugir()
    pasar(p, c.AVISO_RUGIDO + 0.05)
    assert p.rugido > 0
    p.voltear()
    assert p.miradas == 0 and p.sustos == 1 and "susto" in p.eventos


def test_tres_sustos_pierden():
    p = en_la_torre()
    p.miradas, p.sustos, p.rugido = 1, c.SUSTOS - 1, 0.3
    p.voltear()
    assert p.estado == "derrota" and p.como_perdio == "sustos"


def test_si_no_mira_a_tiempo_gana_el_rumor():
    p = en_la_torre()
    pasar(p, c.TIEMPO_TORRE + 0.1)
    assert p.estado == "derrota" and p.como_perdio == "tiempo"


def test_la_computadora_ruge_sola():
    p = en_la_torre(dos=False)
    p.voltear()
    pasar(p, 2.0)
    assert "inhala" in p.eventos


def test_las_partidas_terminan_a_tiempo():
    for semilla in range(20):
        p = jugar(RobotElla(0.3, semilla), RobotTigre(0.3, semilla), semilla)
        assert p.estado in ("victoria", "derrota") and p.t < 120


def test_tres_gritos_hacen_crecer_al_tigre():
    p = en_carrera(recorrido=c.META * 0.249)
    pasar(p, 0.5)
    assert p.voces == 1 and "voz" in p.eventos
    p.recorrido = c.META * 0.8
    pasar(p, 0.5)
    assert p.voces == 3


def test_corazon_escudo_y_mentira():
    p = en_carrera(vidas=3)
    poner(p, "corazon")
    pasar(p, 0.5)
    assert p.vidas == 4
    poner(p, "escudo")
    pasar(p, 0.5)
    poner(p, "poste")
    pasar(p, 0.5)
    assert p.vidas == 4 and not p.escudo and "escudo_roto" in p.eventos
    p = en_carrera(voces=2)
    poner(p, "mentira")
    pasar(p, 0.5)
    assert p.voces == 1 and not p.puede_atacar()


def test_alan_a_caballo_se_aleja_y_si_se_lo_quitas_tienes_turbo():
    p = en_carrera()
    p.ella.carril, p.tigre.carril = 1, 0
    antes = p.z_tigre()
    poner(p, "caballo", 0)
    pasar(p, 1.0)
    assert p.galope > 0 and p.z_tigre() > antes
    p = en_carrera()
    p.tigre.carril = p.tigre.x = 1
    normal = p.velocidad()
    poner(p, "caballo", 0)
    pasar(p, 1.0)
    assert p.galope == 0 and p.turbo > 0 and p.velocidad() > normal and "quitado" in p.eventos


def test_la_lluvia_del_vecino_cae_en_los_tres_carriles():
    p = en_carrera()
    p.ella.carril, p.tigre.carril = 1, 0
    p.lluvia, p.recarga = True, 0
    p.atacar()
    pasar(p, c.CARGA_RUGIDO + 0.05)
    assert p.vidas == c.VIDAS - 1 and not p.lluvia


def test_alan_va_adelante_y_los_obstaculos_igual_llegan_a_ella():
    p = en_carrera()
    assert p.z_tigre() > 0
    p.ella.carril, p.tigre.carril = 0, 0
    poner(p, "poste", 0)
    pasar(p, 1.5)
    assert p.vidas == c.VIDAS - 1


def test_cada_chismoso_hace_algo_distinto():
    p = en_carrera()
    p.recorrido = c.META * 0.5 + 1
    pasar(p, 0.05)
    assert p.gritos == 2 and p.proximo_tren <= p.t
    pasar(p, 0.5)
    p.recorrido = c.META * 0.75 + 1
    pasar(p, 0.05)
    assert p.gritos == 3 and p.lluvia


def test_agarrar_un_potenciador_no_detiene_el_juego():
    p = Partida(semilla=1)
    p.estado, p.t = "carrera", 20.0
    poner(p, "corazon", segundos=0.6)
    t = p.t
    pasar(p, 1.0)
    assert p.t > t + 0.5
    assert p.ultimo_premio == "corazon" and p.aviso_premio > 0

def test_la_mentira_no_se_deshace_al_cuadro_siguiente():
    p = en_carrera(recorrido=c.META * 0.6)
    assert p.voces == 2
    poner(p, "mentira")
    pasar(p, 0.5)
    assert p.voces == 1 and p.gritos == 2


def test_en_la_torre_se_mira_una_vez_por_voz():
    p = en_la_torre()
    p.voces = 1
    p.voltear()
    assert p.estado == "victoria"


def test_el_tren_golpea_aunque_te_metas_cuando_ya_paso_el_frente():
    p = en_carrera(recorrido=c.META * 0.5)
    tren = Cosa("tren", 1, "verde")
    tren.z = -2.0                       # el frente ya paso, la cola sigue al lado
    p.cosas.append(tren)
    p.mover(1)
    pasar(p, 0.2)
    assert p.vidas == c.VIDAS - 1


def test_con_un_tren_la_fila_igual_deja_salida():
    p = en_carrera(recorrido=c.META * 0.5)
    for fila in [f for nivel in c.FILAS for f in nivel]:
        for carril in (-1, 0, 1):
            nueva = p._con_salida(fila, {carril})
            libres = [t for k, t in zip((-1, 0, 1), nueva) if k != carril and (t is None or t in c.BAJOS)]
            assert libres, (fila, carril, nueva)


def test_castillo_aparece_una_vez_y_tira_un_lapiz_por_carril():
    p = Partida(semilla=1)
    p.estado, p.t = "carrera", 40.0
    p.gritos = p.voces = 2
    p.proximo_tren = 999.0          # sin trenes, que le quitarian un carril a los lapices
    p.recorrido = c.META * c.CASTILLO + 1
    pasar(p, 0.05)
    assert p.castillo is not None and not [x for x in p.cosas if x.tipo == "lapiz"]   # primero entra
    pasar(p, c.CASTILLO_LANZA + 0.1)
    lapices = [x for x in p.cosas if x.tipo == "lapiz"]
    assert len(lapices) == 3 and "lapiz" in c.BAJOS
    pasar(p, 0.05)
    assert len([x for x in p.cosas if x.tipo == "lapiz"]) == 3     # no vuelve a tirar


def test_las_cajas_bajas_se_saltan_y_las_altas_no():
    for tipo in c.OBSTACULOS:
        if tipo == "tren":
            continue
        alto = c.CAJAS[tipo][2]
        assert (alto < c.ALTURA_SALTO) == (tipo in c.BAJOS), tipo


def test_el_choque_cuenta_donde_se_ve_no_el_carril_al_que_va():
    p = en_carrera()
    p.ella.carril, p.ella.x = 1, 0.1        # acaba de apretar la flecha: aun esta casi en el centro
    cono = Cosa("cono", 0)
    cono.z = 0
    assert p.ella.toca(cono)
    p.ella.x = 0.9
    assert not p.ella.toca(cono)


def test_la_patadita_te_aleja_sin_quitar_vida_y_se_esquiva():
    p = en_carrera()
    p.dos_jugadores = True                  # Alan quieto en su carril, sin tanques
    p.proximo_tren = 999
    p.ella.carril = p.tigre.carril = 0
    p.turbo = c.TURBO                       # con turbo te le pegas
    antes = p.z_tigre()
    pasar(p, c.AVISO_PATADA + 0.1)
    assert "amaga" in p.eventos and "patadita" in p.eventos
    assert p.vidas == c.VIDAS and p.z_tigre() > antes
    p = en_carrera()
    p.dos_jugadores = True
    p.proximo_tren = 999
    p.ella.carril = p.tigre.carril = 0
    p.turbo = c.TURBO
    pasar(p, 0.1)
    p.mover(1)                              # se cambia de carril cuando levanta la pierna
    pasar(p, c.AVISO_PATADA)
    assert "patadita" not in p.eventos


# --- Cajas sorpresa y poderes ---
def con_poder(quien, poder, **cambios):
    p = en_carrera(**cambios)
    p.proxima_caja = 9999
    p.manos[quien].poder = poder
    return p


def test_la_caja_gira_la_ruleta_y_luego_da_un_poder():
    p = en_carrera()
    p.tigre.carril = 1
    p.tigre.x = 1.0
    poner(p, "caja", 0)
    pasar(p, 0.3)
    mano = p.manos["tu"]
    assert mano.poder and not mano.lista() and not poderes.usar(p, "tu")
    pasar(p, c.RULETA)
    assert mano.lista() and "poder_listo" in p.eventos


def test_alan_agarra_la_caja_de_su_carril_y_la_usa_solo():
    p = en_carrera()
    p.tigre.carril, p.tigre.x = 1, 1.0
    cosa = Cosa("caja", 1)
    cosa.z = p.z_tigre() + 2
    p.cosas.append(cosa)
    pasar(p, 0.2)
    assert p.manos["alan"].poder and cosa not in p.cosas
    pasar(p, c.RULETA + c.ALAN_GUARDA[1] + 0.2)
    assert p.manos["alan"].poder is None


def test_la_combi_no_recibe_golpes_y_corre_mas():
    p = con_poder("tu", "combi")
    antes = p.velocidad()
    p.voltear()
    assert p.velocidad() > antes and "foto_borrosa" not in p.eventos
    poner(p, "poste")
    pasar(p, 0.5)
    assert p.vidas == c.VIDAS and "atropella" in p.eventos


def test_la_llanta_marea_a_alan_solo_en_su_carril():
    for carril, acierta in ((0, True), (1, False)):
        p = con_poder("tu", "llanta")
        p.tigre.carril, p.tigre.x = carril, float(carril)
        p.voltear()
        pasar(p, 1.0)
        assert ("llanta_acierta" in p.eventos) == acierta


def test_el_gaaa_limpia_la_via_y_el_tanque():
    p = con_poder("tu", "gaaa")
    p.atacar()
    poner(p, "poste", 0, 0.8)
    p.voltear()
    assert not p.cosas and p.carga == 0


def test_el_yapeo_cura_o_da_escudo():
    p = con_poder("tu", "yape", vidas=2)
    p.voltear()
    assert p.vidas == 3 and not p.escudo
    p = con_poder("tu", "yape")
    p.voltear()
    assert p.vidas == c.VIDAS and p.escudo


def test_no_vayan_le_quita_el_poder_a_alan():
    p = con_poder("tu", "novayan")
    p.manos["alan"].poder, p.lluvia = "tren", True
    p.voltear()
    assert p.manos["alan"].poder is None and not p.lluvia and not p.puede_atacar()


def test_bebito_hace_bailar_a_alan_y_el_reggaeton_voltea_tus_flechas():
    p = con_poder("tu", "bebito")
    p.voltear()
    assert not p.puede_atacar()
    pasar(p, c.DURA_BAILE_ALAN + 0.1)
    assert p.puede_atacar()
    p = con_poder("alan", "reggaeton")
    poderes.usar(p, "alan")
    p.mover(1)
    assert p.ella.carril == -1


def test_el_tren_de_alan_va_a_tu_carril():
    p = con_poder("alan", "tren")
    p.ella.carril = -1
    assert poderes.usar(p, "alan")
    assert [x.carril for x in p.cosas if x.tipo == "tren"] == [-1]


def test_el_cono_que_patea_alan_se_puede_saltar_o_esquivar():
    for accion in ("nada", "saltar", "mover"):
        p = con_poder("alan", "patada")
        poderes.usar(p, "alan")
        pasar(p, c.LLEGA_PATEADO - 0.25)
        if accion == "saltar":
            p.saltar()
        elif accion == "mover":
            p.mover(1)
        pasar(p, 0.6)
        assert p.vidas == c.VIDAS - (accion == "nada"), accion


def test_cada_poder_tiene_su_aviso_en_pantalla():
    import dibujo_poderes
    import sonidos
    p = en_carrera()
    for quien in (poderes.TU, poderes.ALAN):
        for poder in poderes.pesos(p, quien):
            assert f"{quien}_{poder}" in dibujo_poderes.AVISOS_PODER and poder in dibujo_poderes.RULETAS[quien]
            clave = f"{quien}_{poder}"
            assert (sonidos.MEMES / f"{clave}.ogg").exists() or clave in sonidos.efectos(), clave
