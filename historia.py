"""La historia antes de jugar, como novela visual.

Cada escena: fondo ("tv", "fotos" o "lima"), personajes (imagen, x, alto), tamano
de la silueta de Alan a lo lejos (0 = no hay) y lineas (quien, texto). "quien" es la
imagen del que habla, para animarla; "TU" es el personaje que eligio el jugador.
"""

ESCENAS = (
    {"fondo": "tv", "sombra": 0,
     "personajes": (("bayly", 380, 400), ("psiquico", 900, 400)),
     "lineas": (("bayly", "Me lo contó un abogado de apellido italiano: Alan no murió. Vive en Suiza."),
                ("psiquico", "He tocado el pulso de quienes estuvieron cerca de él... y no lo siento muerto."))},
    {"fondo": "fotos", "sombra": 0, "personajes": (),
     "lineas": (("", "Estudias visión por computadora. Pasas tu detector de caras por las fotos virales..."),
                ("", "Tres fotos. La misma cara. ALAN GARCÍA."))},
    {"fondo": "lima", "sombra": 0,
     "personajes": (("TU", 640, 330),),
     "lineas": (("TU", "Mi detector dice que es él. Voy a confirmarlo."),)},
    {"fondo": "lima", "sombra": 160, "grito": 0,
     "personajes": (("TU", 640, 330), ("tia", 230, 330)),
     "lineas": (("tia", "¡Lo vieron en el tren, por Bayóvar!"),)},
    {"fondo": "lima", "sombra": 300, "grito": 1,
     "personajes": (("TU", 640, 330), ("cobrador", 1050, 330)),
     "lineas": (("cobrador", "¡Yo lo vi! ¡Corre por los rieles como loco!"),)},
    {"fondo": "lima", "sombra": 520, "grito": 2,
     "personajes": (("TU", 640, 330), ("vecino", 230, 330)),
     "lineas": (("vecino", "¡Y tira tanques de agua al que lo sigue!"),)},
    {"fondo": "lima", "sombra": 0, "controles": True,
     "personajes": (("TU", 380, 300), ("alan_grita", 900, 330)),
     "lineas": (("", "Usa las flechas de tu teclado para mover a tu personaje y saltar."),
                ("", "Jugador 2: A D me muevo, W salto. Tanque: S de frente, Q y E en diagonal."),
                ("alan_grita", "¡Demuéstrenlo, pues, imbéciles!"))},
)

# Fotos "virales" de la segunda escena: cuerpo, cara pegada, pie de foto
FOTOS = (("tia", "¿Rumbo a París?"), ("cobrador", "¿En el vagón?"), ("vecino", "¿Bayóvar?"))

# Solo los protagonistas llevan nombre en la caja de dialogo
NOMBRES = {"TU": "TÚ", "bayly": "JAIME BAYLY", "psiquico": "VIDENTE", "alan_grita": "ALAN"}
