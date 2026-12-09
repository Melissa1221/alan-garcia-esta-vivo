"""La historia que se cuenta antes de jugar, como una novela visual.

Cada escena tiene un fondo, los personajes que se ven (imagen, x, altura en pixeles),
el tamano de la sombra del tigre (0 = no hay) y las lineas de dialogo (quien, texto).
"quien" es la imagen del que habla: asi da saltitos mientras habla. "TU" es el personaje
que eligio el jugador. Las personas que gritan no llevan nombre: es gente cualquiera.
"""

ESCENAS = (
    {"fondo": "antiguo", "sombra": 0,
     "personajes": (("rey", 380, 420), ("ministro", 900, 420)),
     "lineas": (("", "China, hace 2300 años..."),
                ("ministro", "Majestad, si una persona le dice que hay un tigre en el mercado, ¿le cree?"),
                ("rey", "No. Un tigre en el mercado... imposible."),
                ("ministro", "¿Y si se lo dicen dos?"),
                ("rey", "Empezaría a dudar."),
                ("ministro", "¿Y si se lo dicen tres?"),
                ("rey", "...Entonces lo creería."))},
    {"fondo": "muralla", "sombra": 0,
     "personajes": (("TU", 640, 330),),
     "lineas": (("", "Hoy. La Gran Muralla China."),
                ("TU", "¡Qué bonita vista! Por fin de vacaciones.")) },
    {"fondo": "muralla", "sombra": 160, "grito": 0,
     "personajes": (("TU", 640, 330), ("gorra", 230, 330)),
     "lineas": (("gorra", "¡UN TIGRE! ¡HAY UN TIGRE!"),
                ("TU", "¿Un tigre? No creo...")) },
    {"fondo": "muralla", "sombra": 300, "grito": 1,
     "personajes": (("TU", 640, 330), ("audifonos", 1050, 330)),
     "lineas": (("audifonos", "¡Yo también lo vi! ¡Está detrás de ti!"),
                ("TU", "Dos personas ya lo dicen...")) },
    {"fondo": "muralla", "sombra": 520, "grito": 2,
     "personajes": (("TU", 640, 330), ("abuelo", 230, 330)),
     "lineas": (("abuelo", "¡CORRE A LA TORRE! ¡Y NO VOLTEES, que te come!"),
                ("TU", "Si lo dicen tres... ¡será verdad! ¡A la torre!")) },
    {"fondo": "muralla", "sombra": 0, "controles": True,
     "personajes": (("TU", 380, 300), ("tigre_ruge", 900, 330)),
     "lineas": (("TU", "Jugador 1: esquiva todo y llega a la torre. Con las flechas me muevo y salto."),
                ("tigre_ruge", "Jugador 2: A D me muevo, W salto. Zarpazo: S de frente, Q y E en diagonal."),
                ("TU", "Nadie lo vio de verdad... En la torre me atreveré a mirarlo.")) },
)


# Solo los protagonistas llevan nombre en la caja de dialogo
NOMBRES = {"TU": "TÚ", "rey": "REY", "ministro": "MINISTRO", "tigre_ruge": "TIGRE"}


def lineas_totales():
    return sum(len(e["lineas"]) for e in ESCENAS)
