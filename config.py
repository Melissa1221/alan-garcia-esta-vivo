"""Todos los numeros del juego en un solo lugar, para ajustar la dificultad."""

ANCHO, ALTO, FPS = 1280, 720, 60

# Colores con significado: azul = jugador 1, naranja = tigre (jugador 2), verde = prueba
CREMA = (240, 228, 205)
TINTA = (30, 27, 24)
GRIS = (150, 140, 125)
GRIS_CLARO = (205, 193, 170)
NARANJA = (240, 90, 30)
VERDE = (25, 150, 105)
AZUL = (35, 95, 190)
AMARILLO = (225, 170, 50)
PIEL = (205, 160, 125)

# Camara
HORIZONTE = 230
SUELO = 490            # y donde pisa la corredora (z = 0)
ANCHO_CARRIL = 235
FOCO = 22
Z_TIGRE_LEJOS, Z_TIGRE_CERCA = -9.5, -4.0      # el tigre corre detras: z negativa

# La pista acelera todo el tiempo
Z_APARECE = 100
VELOCIDAD, ACELERA, VELOCIDAD_MAX = 52, 0.55, 110
TIEMPO_CARRIL = 0.12
DURA_SALTO, ATERRIZAJE = 0.62, 0.18        # tras caer no se puede saltar de inmediato

# Guion en segundos
FIN_INTRO = 3.5
DURA_VOZ = 2.2
TIEMPO = 90.0                  # si llega a cero sin las 3 voces, nadie creyo el rumor: gana ella

# La primera voz grita sola al empezar. Las otras dos se pelean con los chismosos:
# si ella llega primero a uno, lo desmiente; si lo deja pasar y el tigre esta en su carril, el tigre gana una voz.
PRIMERA_VOZ = 0.6
PRIMER_CHISMOSO, CADA_CHISMOSO = 4.5, 7.0
CHISMOSOS_JUNTOS = 2           # ella desmiente a uno; el tigre tiene que adivinar en que carril esperar al otro

TIEMPO_DUELO = 15.0            # como minimo, para el duelo final
DURA_CARTEL = 2.5              # pausa que explica el duelo

# Vidas y golpes
VIDAS = 4
INVULNERABLE, FRENO = 1.0, 0.35
MAREO = 1.2                    # el tigre se marea si choca: no puede atacar
OBSTACULOS = ("jarron", "sacos", "barricada", "caseta")
BAJOS = ("jarron", "sacos", "barricada")         # se pueden saltar

# Filas de obstaculos (izquierda, centro, derecha), una lista por cada voz
N = None
FILAS = (
    (("jarron", N, N), (N, "jarron", N), (N, N, "jarron"), ("sacos", N, "jarron"), (N, "sacos", "jarron")),
    (("caseta", "jarron", N), (N, N, "sacos"), ("jarron", N, "caseta"), ("barricada", "barricada", "barricada"),
     (N, N, "jarron"), (N, "caseta", N)),
    (("caseta", "barricada", "caseta"), ("barricada", "barricada", "barricada"), ("caseta", N, N),
     (N, "caseta", N), (N, N, "caseta"), ("barricada", "caseta", "barricada")),
)
CADA_FILA, CADA_FILA_MIN = 1.7, 0.95       # el tiempo entre filas baja con la partida

# Lo que se recoge
PRIMERA_PRUEBA, CADA_PRUEBA = 9.0, 12.0
T_TERCERA_PRUEBA = 42.0        # recien cuando ya gritaron las tres voces
PRIMER_PODER, CADA_PODER = 6.0, 5.5
PODERES_ELLA = ("corazon", "tapones", "corazon", "testigo")   # la proxima voz no cuenta, quita una voz, +1 de valor
PODERES_TIGRE = ("garra", "megafono")
DURA_GARRA = 6.0

# El zarpazo: segundos de recarga segun cuantas voces van
RECARGA = {1: 1.3, 2: 1.15, 3: 1.0}
RECARGA_SI_FALLA = 0.4         # castigo por atacar sin pensar
CARGA = 0.30                   # aviso antes del zarpazo
CARGA_RUGIDO = 0.65            # el rugido ataca los 3 carriles

# El tigre de la computadora (modo 1 jugador): segundos que tarda en decidir
IA_REFLEJO = (0.2, 0.42)

# Voltear: hay que mantener ESPACIO sin que el tigre acierte
DURA_VOLTEAR = 0.9
