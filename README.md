# No voltees

Juego en PyGame para 1 o 2 jugadores sobre el proverbio chino 三人成虎, *"tres personas hacen un tigre"*:
si tres personas repiten un rumor, termina pareciendo verdad.
CC431 Computación Gráfica, GameJam 2026-2.

Corres por la Gran Muralla China mientras la gente grita que hay un tigre detrás de ti.
Cada grito lo hace crecer. Al llegar a la torre tienes que atreverte a mirarlo tres veces.

## Cómo jugar

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

| | Teclas |
|---|---|
| Jugador 1 (corredora) | ← → cambiar de carril, ↑ saltar, ESPACIO mirar (solo en la torre) |
| Jugador 2 (tigre) | A D cambiar de carril, W saltar, S zarpazo de frente, Q / E zarpazo en diagonal |
| General | ENTER saltar la historia, ESC pausa, P pantalla completa |

En modo 1 jugador el tigre lo maneja la computadora.

- **Azul** ayuda a la corredora y **naranja** es del tigre. El carril donde va a caer el zarpazo se pinta de naranja.
- Potenciadores: corazón (+1 vida), escudo, "¡es mentira!" (el tigre se encoge) y megáfono (si lo agarra el tigre, su zarpazo cae en los tres carriles).
- En la torre, cada ESPACIO es una mirada. Si miras mientras el tigre ruge, te asustas y pierdes una.

## Código

| Archivo | Qué hace |
|---|---|
| `config.py` | Todos los números del juego (velocidad, vidas, tiempos) |
| `partida.py` | Las reglas. No usa pygame, por eso se puede probar sola |
| `dibujo.py` | Proyección en perspectiva, pista, personajes, efectos y pantallas |
| `historia.py` | El guion de la introducción |
| `sonidos.py` | Efectos y música generados con ondas (no hay archivos de audio) |
| `main.py` | Ventana, teclado y cambio de escenas |
| `tests/` | Pruebas de las reglas y jugadores simulados para medir la dificultad |
| `herramientas/` | Scripts para preparar las imágenes |

La pista se dibuja con una proyección en perspectiva: un punto a distancia `z` se escala por
`FOCO / (FOCO + z)`, así lo que está al doble de lejos se ve a la mitad. Las curvas y subidas
desplazan los puntos lejanos en proporción a `z²`.

```
.venv/bin/pip install pytest
.venv/bin/python -m pytest          # pruebas de las reglas
.venv/bin/python tests/robots.py    # porcentaje de victorias según la habilidad
```

## Arte

Las figuras voxel (personajes, tigre, obstáculos, torre y fondos) se generaron con IA a partir de
referencias de estilo, sobre fondo verde. Después se recortaron con `herramientas/recortar.py`
(máscara por color y componentes conexos con OpenCV). La segunda pisada de la corredora se armó
espejando solo las piernas con `herramientas/piernas.py`. La pista, las almenas, los potenciadores,
las partículas y toda la animación se dibujan con código.
