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
VIDAS = 4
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
CARGA = 0.45           # aviso (el carril se pinta): da tiempo a reaccionar a quien recien juega
RECARGA = 1.6          # segundos antes de poder lanzarse otra vez
RECARGA_SI_FALLA = 0.4 # castigo por lanzarse sin pensar

# Los tres gritos: al pasar estos puntos del camino alguien grita "¡tigre!" y el tigre crece
GRITOS = (0.25, 0.5, 0.75)
RECARGA_POR_VOZ = 0.2          # cada voz hace al tigre mas agresivo
SIN_ZARPAZOS = 8.0             # los primeros segundos el tigre no ataca: equivocarse cuesta poco

# Potenciadores. Azul = ayuda a J1. Naranja = ayuda al tigre (J1 puede agarrarlo para quitarselo)
PARA_ELLA = ("corazon", "escudo", "mentira")
PARA_TIGRE = ("megafono",)
PREMIOS = PARA_ELLA + PARA_TIGRE
PRIMEROS_PREMIOS = ((7.0, "corazon"), (14.0, "megafono"), (21.0, "escudo"), (28.0, "mentira"))
CADA_PREMIO = 10.0             # despues de presentarlos todos, uno al azar cada tanto
PRESENTAR = 2.2                # la primera vez que aparece cada uno, el juego se detiene a explicarlo
PRESENTAR_A = 38.0             # distancia a la que se detiene
MENTIRA = 4.0                  # segundos que el tigre queda confundido
CARGA_RUGIDO = 0.75            # con el megafono, el zarpazo cae en los 3 carriles: hay que saltar
HITSTOP = 0.07                 # congelado breve al agarrar algo o recibir un golpe
BUFFER_SALTO = 0.12            # saltar un instante antes de poder igual cuenta

# El tigre de la computadora (modo 1 jugador): segundos que tarda en decidir
IA_REFLEJO = (0.4, 0.7)

# En la torre: tres voces hicieron al tigre, tres miradas lo deshacen
SIN_FILAS = 0.88       # desde aqui no salen obstaculos: el camino hacia la torre queda libre
DURA_ENTRADA = 2.0     # corre hasta la puerta de la torre y entra: asi se entiende que llego al final
DURA_DUDA = 3.0        # la escena se detiene: las tres voces vuelven a gritar y ella duda
MIRADAS = 3            # cada toque de ESPACIO es una mirada; con tres, el rumor se deshace
BLOQUEO_MIRADA = 0.9   # la cabeza tarda en girar: no sirve machacar la tecla
AVISO_RUGIDO = 0.6     # el tigre inhala (aviso) antes de rugir
AVISO_RUGIDO_J2 = 0.45
DURA_RUGIDO = 0.5      # mirar mientras ruge asusta: pierde una mirada
RECARGA_RUGIDO = 1.2
CPU_RUGE = (0.8, 2.0)  # segundos que espera la computadora antes de rugir otra vez
SUSTOS = 3             # con tres sustos, se rinde
TIEMPO_TORRE = 15.0    # si no termina de mirar en este tiempo, el rumor gana
