"""La historia que se cuenta antes de jugar, como una novela visual.

Cada escena tiene un fondo, los personajes que se ven (imagen, x, altura en pixeles),
el tamano de la sombra del tigre (0 = no hay) y las lineas de dialogo (quien, texto).
"TU" se reemplaza por el personaje que eligio el jugador.
"""

ESCENAS = (
    {"fondo": "antiguo", "sombra": 0,
     "personajes": (("rey", 380, 420), ("ministro", 900, 420)),
     "lineas": (("", "China, hace 2300 años..."),
                ("MINISTRO", "Majestad, si una persona le dice que hay un tigre en el mercado, ¿le cree?"),
                ("REY", "No. Un tigre en el mercado... imposible."),
                ("MINISTRO", "¿Y si se lo dicen dos?"),
                ("REY", "Empezaría a dudar."),
                ("MINISTRO", "¿Y si se lo dicen tres?"),
                ("REY", "...Entonces lo creería."))},
    {"fondo": "muralla", "sombra": 0,
     "personajes": (("TU", 640, 330),),
     "lineas": (("", "Hoy. La Gran Muralla China."),
                ("TU", "¡Qué bonita vista! Por fin de vacaciones.")) },
    {"fondo": "muralla", "sombra": 160, "grito": 0,
     "personajes": (("TU", 640, 330), ("gorra", 230, 330)),
     "lineas": (("CHICO DE GORRA", "¡UN TIGRE! ¡HAY UN TIGRE!"),
                ("TU", "¿Un tigre? No creo...")) },
    {"fondo": "muralla", "sombra": 300, "grito": 1,
     "personajes": (("TU", 640, 330), ("audifonos", 1050, 330)),
     "lineas": (("CHICA DE AUDÍFONOS", "¡Yo también lo vi! ¡Está detrás de ti!"),
                ("TU", "Dos personas ya lo dicen...")) },
    {"fondo": "muralla", "sombra": 520, "grito": 2,
     "personajes": (("TU", 640, 330), ("abuelo", 230, 330)),
     "lineas": (("ABUELO", "¡CORRE! ¡NO VOLTEES!"),
                ("TU", "Si lo dicen tres... ¡será verdad!")) },
    {"fondo": "muralla", "sombra": 0, "controles": True,
     "personajes": (("TU", 380, 300), ("tigre_ruge", 900, 330)),
     "lineas": (("TU", "Jugador 1: esquiva todo y llega a la torre. Con las flechas me muevo y salto."),
                ("TIGRE", "Jugador 2: yo te voy a alcanzar. A D me muevo, W salto, S me lanzo."),
                ("TU", "Y en la torre... ¿me atreveré a voltear?")) },
)


def lineas_totales():
    return sum(len(e["lineas"]) for e in ESCENAS)
