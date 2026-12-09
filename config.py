"""Todos los numeros del juego en un solo lugar, para ajustar la dificultad."""

ANCHO, ALTO, FPS = 1280, 720, 60

# Colores: azul = jugador 1, naranja = tigre (jugador 2)
BLANCO = (255, 255, 255)
NEGRO = (25, 22, 30)
AZUL = (40, 110, 220)
NARANJA = (245, 120, 20)
ROJO = (225, 45, 60)
VERDE = (40, 170, 90)
GRIS = (120, 120, 130)

# Camara: la pista se proyecta en perspectiva
HORIZONTE = 360        # y donde la pista se pierde a lo lejos
SUELO = 650            # y donde pisa la corredora (z = 0)
ANCHO_CARRIL = 250
FOCO = 22
Z_APARECE = 100
Z_TIGRE_LEJOS, Z_TIGRE_CERCA = -9.0, -4.5      # el tigre corre detras (z negativa); se acerca con cada golpe

# La carrera: hay que llegar a la torre
META = 3600            # distancia hasta la torre (casi un minuto)
FIN_INTRO = 2.0        # segundos de "¡CORRE!" antes de que salgan obstaculos
VELOCIDAD, ACELERA, VELOCIDAD_MAX = 46, 0.55, 88
TIEMPO_CARRIL = 0.12
DURA_SALTO, ATERRIZAJE = 0.62, 0.18        # tras caer no se puede saltar de inmediato

# Vidas y golpes
VIDAS = 5
INVULNERABLE, FRENO = 1.0, 0.35
MAREO = 1.2            # el tigre se marea si choca con algo: no puede lanzarse

# Obstaculos: los tres primeros se saltan, la caseta no
OBSTACULOS = ("jarron", "sacos", "barricada", "caseta")
BAJOS = ("jarron", "sacos", "barricada")

# Filas de obstaculos (izquierda, centro, derecha). Hay tres niveles: se pasa al
# siguiente al recorrer un tercio del camino. Toda fila deja una salida.
N = None
FILAS = (
    (("jarron", N, N), (N, "jarron", N), (N, N, "jarron"), ("sacos", N, "jarron"), (N, "sacos", "jarron")),
    (("caseta", "jarron", N), (N, N, "sacos"), ("jarron", N, "caseta"), ("barricada", "barricada", "barricada"),
     (N, "caseta", N), ("sacos", "caseta", N)),
    (("caseta", "barricada", "caseta"), ("barricada", "barricada", "barricada"), ("caseta", N, "caseta"),
     (N, "caseta", "jarron"), ("caseta", "sacos", N), ("barricada", "caseta", "barricada")),
)
CADA_FILA, CADA_FILA_MIN = 1.9, 1.15        # segundos entre filas; baja con la partida

# El tigre se lanza sobre el carril donde esta
CARGA = 0.5            # aviso (el carril se pinta): da tiempo a reaccionar a quien recien juega
RECARGA = 1.6          # segundos antes de poder lanzarse otra vez
RECARGA_SI_FALLA = 0.4 # castigo por lanzarse sin pensar

# El tigre de la computadora (modo 1 jugador): segundos que tarda en decidir
IA_REFLEJO = (0.4, 0.7)

# En la torre: mantener ESPACIO para voltear, sin que el tigre acierte
DURA_CARTEL = 2.2
DURA_VOLTEAR = 0.9
TIEMPO_DUELO = 12.0    # si no logra voltear en este tiempo, gana el tigre
