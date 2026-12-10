"""La historia antes de jugar, como novela visual.

Cada escena: fondo ("tv", "fotos" o "lima"), personajes (imagen, x, alto), tamano
de la sombra del perseguidor (0 = no hay) y lineas (quien, texto). "quien" es la
imagen del que habla, para animarla; "TU" es el personaje que eligio el jugador.
"""

ESCENAS = (
    {"fondo": "tv", "sombra": 0,
     "personajes": (("bayly", 380, 400), ("psiquico", 900, 400)),
     "lineas": (("", "Lima, 2026. En la tele..."),
                ("bayly", "Me lo contó un abogado de apellido italiano: Alan no murió. Vive en un pueblito de Suiza."),
                ("psiquico", "He tocado el pulso de quienes estuvieron cerca de él... y no lo siento muerto."))},
    {"fondo": "fotos", "sombra": 0, "personajes": (),
     "lineas": (("", "Y en las redes aparecieron fotos..."),
                ("", "«Rumbo a París». «En el vagón». ¿Y esa última?"))},
    {"fondo": "lima", "sombra": 0,
     "personajes": (("TU", 640, 330),),
     "lineas": (("TU", "Soy periodista. Si es verdad, es la noticia del siglo."),
                ("TU", "Dicen que anda por Bayóvar. La vía está cerrada por mantenimiento... ¡atajo por los rieles!"))},
    {"fondo": "lima", "sombra": 160, "grito": 0,
     "personajes": (("TU", 640, 330), ("tia", 230, 330)),
     "lineas": (("tia", "¡Dicen que Alan anda en su tren!"),
                ("TU", "¿En el tren? Ya, claro..."))},
    {"fondo": "lima", "sombra": 300, "grito": 1,
     "personajes": (("TU", 640, 330), ("cobrador", 1050, 330)),
     "lineas": (("cobrador", "¡Yo también lo vi! ¡Está detrás de ti!"),
                ("TU", "Dos personas ya lo dicen..."))},
    {"fondo": "lima", "sombra": 520, "grito": 2,
     "personajes": (("TU", 640, 330), ("vecino", 230, 330)),
     "lineas": (("vecino", "¡CORRE A BAYÓVAR! ¡Y NO VOLTEES, que te alcanza!"),
                ("TU", "Si lo dicen tres... ¡será verdad! ¡A Bayóvar!"))},
    {"fondo": "lima", "sombra": 0, "controles": True,
     "personajes": (("TU", 380, 300), ("alan_grita", 900, 330)),
     "lineas": (("TU", "Jugador 1: esquiva todo y llega a Bayóvar. Con las flechas me muevo y salto."),
                ("alan_grita", "Jugador 2: A D me muevo, W salto. Manotazo: S de frente, Q y E en diagonal."),
                ("TU", "Nadie lo vio de verdad... En Bayóvar lo voy a verificar."))},
)

# Fotos "virales" de la segunda escena: cuerpo, cara pegada, pie de foto
FOTOS = (("tia", "¿Rumbo a París?"), ("cobrador", "¿En el vagón?"), ("gatito", "¿Bayóvar?"))

# Solo los protagonistas llevan nombre en la caja de dialogo
NOMBRES = {"TU": "TÚ", "bayly": "JAIME BAYLY", "psiquico": "VIDENTE", "alan_grita": "ALAN"}
