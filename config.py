"""Todos los numeros del juego en un solo lugar, para ajustar la dificultad."""

ANCHO, ALTO, FPS = 1280, 720, 60

# Azul = jugador 1, naranja = tigre (jugador 2)
BLANCO = (255, 255, 255)
NEGRO = (18, 16, 24)
AZUL = (40, 120, 240)
NARANJA = (255, 125, 0)
ROJO = (215, 30, 50)
VERDE = (0, 190, 125)     # verde azulado: mas claro que el rojo, se distingue sin ver colores
AMARILLO = (255, 215, 0)
VACIO = (92, 88, 108)      # ranuras vacias de las barras

# Camara en perspectiva
HORIZONTE = 360        # y donde la pista se pierde a lo lejos
SUELO = 650            # y donde pisa la corredora (z = 0)
ANCHO_CARRIL = 250
FOCO = 22
Z_APARECE = 100
Z_ALAN_CERCA, Z_ALAN_LEJOS = 12.0, 22.0       # Alan corre adelante; se aleja con cada vida perdida

META = 3600            # distancia hasta la torre (casi un minuto)
FIN_INTRO = 2.0        # segundos de "¡CORRE!" antes de que salgan obstaculos
VELOCIDAD, ACELERA, VELOCIDAD_MAX = 44, 0.5, 80
TIEMPO_CARRIL = 0.12
DURA_SALTO, ATERRIZAJE = 0.62, 0.18        # tras caer no se puede saltar de inmediato

VIDAS = 4
INVULNERABLE, FRENO = 1.0, 0.35
MAREO = 1.2            # el tigre mareado no puede lanzarse

# Los tres primeros se saltan, el poste no
OBSTACULOS = ("cono", "carretilla", "barrera", "poste", "lapiz", "pateado")
BAJOS = ("cono", "carretilla", "barrera", "lapiz", "pateado")
# Cajas de colision (ancho y fondo en carriles, alto en "pisos"): las bajas se saltan
CUERPO = (0.5, 0.6, 2.0)
ALTURA_SALTO = 1.0                 # en el aire, la caja sube a esta altura
CAJAS = {"cono": (0.5, 0.6, 0.9), "carretilla": (0.7, 0.8, 0.8), "barrera": (0.9, 0.6, 0.85),
         "poste": (0.3, 0.4, 2.4), "lapiz": (0.9, 0.5, 0.35), "tanque": (0.8, 0.8, 0.9),
         "pateado": (0.5, 0.6, 0.9)}     # el cono que patea Alan con su poder
CAJA_PREMIO = (0.9, 0.9, 1.4)      # generosa: agarrar perdona

# Filas (izquierda, centro, derecha) por nivel; se sube de nivel cada tercio del
# camino. Toda fila deja una salida.
N = None
FILAS = (
    (("cono", N, N), (N, "cono", N), (N, N, "cono"), ("carretilla", N, "cono"), (N, "carretilla", "cono")),
    (("poste", "cono", N), (N, N, "carretilla"), ("cono", N, "poste"), ("barrera", "barrera", "barrera"),
     (N, "poste", N), ("carretilla", "poste", N)),
    (("poste", "barrera", "poste"), ("barrera", "barrera", "barrera"), ("poste", N, "poste"),
     (N, "poste", "cono"), ("poste", "carretilla", N), ("barrera", "poste", "barrera")),
)
CADA_FILA, CADA_FILA_MIN = 2.0, 1.3        # segundos entre filas; baja con la partida

# Trenes de la Linea 1: vienen de frente por un carril, mas rapido que la pista
TREN_DESDE = 0.3               # aparecen desde este punto del camino
CADA_TREN = (8.0, 13.0)       # segundos entre trenes
VELOCIDAD_TREN = 30            # se suma a la velocidad de la pista
LARGO_TREN = 16                # en unidades de z
CAJA_TREN = (0.9, 3.0)         # ancho y alto; el fondo es LARGO_TREN
PINTURAS = ("verde", "verde", "verde", "kitty", "tomas")

CARGA = 0.75           # lo que tarda el tanque en llegar (el carril se pinta)
RECARGA = 2.0
RECARGA_SI_FALLA = 0.4

GRITOS = (0.25, 0.5, 0.75)     # fracciones del camino donde grita cada chismoso
CASTILLO = 0.62                # ahi aparece Castillo y tira sus lapices
CASTILLO_LANZA = 0.8           # segundos desde que entra hasta que los lapices caen en la via
Z_LAPIZ = 55.0                 # donde caen: lo bastante cerca para ver que vienen de el
RECARGA_POR_VOZ = 0.2          # cada voz acorta la recarga de Alan
SIN_ZARPAZOS = 8.0             # segundos iniciales sin ataques

# Azul = ayuda a J1. Naranja = ayuda a Alan (J1 puede agarrarlo para quitarselo)
PARA_ELLA = ("corazon", "escudo", "mentira")
PARA_TIGRE = ("caballo",)
PREMIOS = PARA_ELLA + PARA_TIGRE
PRIMEROS_PREMIOS = ((7.0, "corazon"), (14.0, "caballo"), (21.0, "escudo"), (28.0, "mentira"))
CADA_PREMIO = 10.0             # (sin uso: despues de presentarlos, solo salen cajas sorpresa)

# Cajas sorpresa: una fila de cajas cada tanto; cada una da un poder (ver poderes.py)
PRIMERA_CAJA, CADA_CAJA = 10.0, 8.0
RULETA = 0.9                   # segundos que gira antes de poder usarlo
ALAN_GUARDA = (0.6, 2.0)       # segundos que Alan se guarda el suyo
DURA_COMBI = 3.5               # vas en combi: nada te golpea
COMBI_CORRE = 1.3              # y avanzas mas rapido
DURA_BAILE, DURA_BAILE_ALAN = 2.5, 3.0     # tu: flechas al reves; Alan: baila y no ataca
DURA_BILLETES = 3.0            # billetes que tapan la vista
VELOCIDAD_LLANTA = 45
MAREO_LLANTA = MAREO_NOVAYAN = 2.5
LLEGA_PATEADO = 0.9            # segundos que tarda en llegarte el cono de Alan
AVISO_PREMIO = 2.5             # segundos que se ve la frase del potenciador
MENTIRA = 4.0                  # segundos que Alan queda confundido
CARGA_RUGIDO = 0.75            # la lluvia de tanques cae en los 3 carriles
GALOPE = 5.0                   # Alan a caballo: se aleja y recarga el doble de rapido
TURBO = 3.0                    # si tu le quitas el caballo: corres mas rapido
TURBO_VELOCIDAD = 1.25
# Patadita: si te pegas a Alan en su carril, te patea hacia atras. No quita vida: te aleja y te frena.
Z_PATADA = 11.0                # mas cerca que esto (con turbo o con Alan mareado) y en su carril
AVISO_PATADA = 0.45            # levanta la pierna: tiempo para cambiarte de carril
EMPUJON = 1.2                  # lo que dura el empujon hacia atras
ENTRE_PATADAS = 4.0
HITSTOP = 0.07                 # congelado breve al agarrar algo o recibir un golpe
BUFFER_SALTO = 0.12            # saltar un instante antes de poder igual cuenta

IA_REFLEJO = (0.55, 0.9)       # segundos que tarda en decidir Alan cuando lo maneja la computadora

# Bayovar: hay que tomarle una foto por cada voz
SIN_FILAS = 0.88       # desde aqui no salen obstaculos
DURA_ENTRADA = 2.0
DURA_DUDA = 3.0
MIRADAS = 3
BLOQUEO_MIRADA = 0.9   # espera entre miradas: no sirve machacar la tecla
AVISO_RUGIDO = 0.6     # Alan toma aire antes de gritar
AVISO_RUGIDO_J2 = 0.45
DURA_RUGIDO = 0.5      # la foto mientras grita sale movida
RECARGA_RUGIDO = 1.2
CPU_RUGE = (0.8, 2.0)  # espera extra de la computadora entre gritos
SUSTOS = 3
TIEMPO_TORRE = 15.0
