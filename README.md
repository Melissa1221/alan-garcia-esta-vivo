# Alan García está vivo

Juego en PyGame de un jugador sobre cómo crece un chisme: si varios lo repiten, termina pareciendo verdad.
CC431 Computación Gráfica, GameJam 2026-2.

En la tele, un escritor y un vidente aseguran que Alan García está vivo, y en redes circulan "pruebas".
Estudias visión por computadora y tu detector de caras encuentra a Alan en tres fotos virales. Persigues a Alan por las vías del Tren Eléctrico hasta Bayóvar. Él corre adelante,
te tira tanques de agua y crece cada vez que alguien grita que lo vio. En Bayóvar te reta:
*"Demuéstrenlo, pues, imbéciles"*. Tienes que tomarle una foto por cada chismoso para ver quién es en realidad.

| | |
|---|---|
| ![Noticiero](docs/capturas/1-noticiero.jpg) | ![Fotos virales](docs/capturas/2-fotos.jpg) |
| ![Carrera por la vía](docs/capturas/3-carrera.jpg) | ![Bayóvar](docs/capturas/4-bayovar.jpg) |

## Cómo jugar

Necesita Python 3.12 o 3.13. El script prepara el entorno la primera vez (crea `.venv` e instala pygame)
y después solo abre el juego:

```
git clone https://github.com/Melissa1221/alan-garcia-esta-vivo
cd alan-garcia-esta-vivo
./jugar.sh          # macOS y Linux
jugar.bat           # Windows (o doble clic)
```

A mano: `python3 -m venv .venv`, `.venv/bin/pip install -r requirements.txt` y `.venv/bin/python main.py`
(en Windows, `.venv\Scripts\pip` y `.venv\Scripts\python`).

| | Teclas |
|---|---|
| Tú | ← → cambiar de carril, ↑ saltar, ESPACIO usar tu poder (sin poder, una foto borrosa) |
| General | ENTER saltar la historia, ESC pausa (ahí está qué hace cada poder), P pantalla completa, F1 ver las cajas de choque |

A Alan lo maneja la computadora: esquiva, salta y tira tanques.

- A mitad de camino aparece Castillo y tira un lápiz gigante por carril: hay que saltar.
- Si te pegas demasiado a Alan en su carril, levanta la pierna. Cámbiate o salta, o te da una **patadita** que te manda para atrás (no quita vida).
- **Azul** te ayuda y **naranja** es de Alan. El carril por donde rueda el tanque se pinta de naranja: cámbiate o salta.
- Los trenes de la Línea 1 vienen de frente por un carril. Cada vida que pierdes, Alan se aleja.
- Tres chismosos gritan en el camino y cada grito agranda a Alan; el cobrador además llama un tren y el vecino le pasa una lluvia de tanques a los tres carriles.
- Potenciadores: corazón (+1 vida), escudo, "¡desmentido!" (Alan se encoge y se confunde) y caballo (si lo agarra Alan se aleja y ataca más rápido; si se lo quitas tú, turbo).
- En Bayóvar, cada ESPACIO es una foto: una por cada voz que conserva Alan. Si disparas mientras grita, sale movida.

### Poderes

Cada 8 segundos sale una fila de cajas «?». Al agarrar una gira la ruleta y te guarda un poder; lo usas con
ESPACIO. Alan va adelante y se lleva la caja de su carril. Al que va perdiendo le tocan mejores poderes.

Los tuyos son memes peruanos:

| Poder | Qué hace | Audio |
|---|---|---|
| ¡GAAA! | Limpia la vía y frena el tanque | [Chupetín Trujillo](https://www.youtube.com/watch?v=vCZW3UF5-nU) |
| La combi | Vas en el techo, más rápido, y nada te golpea | [Claudio Revatta](https://www.youtube.com/watch?v=I3lN1usEi80) |
| Ponte una llanta | Le lanzas una llanta a Alan y lo mareas | [Ema](https://www.youtube.com/watch?v=qdbDtUuFE5Q) |
| Yapeo | +1 vida, o escudo si estás completo | [sonido de Yape](https://www.youtube.com/watch?v=YYVr23H9tsk) |
| Bebito Fiu Fiu | Alan baila y no ataca | [Tito Silva x Tefi C](https://www.youtube.com/watch?v=uKnVlPTnGIY) |
| ¡No vayan! | Alan duda y pierde su poder | [Melcochita](https://www.youtube.com/watch?v=3hyGuubP7nk) |

Los de Alan son sus propios memes:

| Poder | Qué hace | Audio |
|---|---|---|
| Caballo viejo | Galopa: no choca y ataca más seguido | [su baile](https://www.youtube.com/watch?v=kwHERGnxc2w) |
| La patada | Te patea un cono: sáltalo | [noticia de 2004](https://www.youtube.com/watch?v=hTe9c-2uCnM) |
| ¡Imbéciles! | Lluvia de tanques | [«Demuéstrenlo, pues»](https://www.youtube.com/watch?v=162pnXvUMIE) |
| La plata llega sola | Los billetes te tapan la vista | [lo cuenta Bayly](https://www.youtube.com/watch?v=QOB4ndCCsMc) |
| Reggaetón de la Estrella | Tus flechas van al revés | [spot de 2006](https://www.youtube.com/watch?v=f01yVgKK7ec) |
| Tren Eléctrico | Un tren a tu carril | Sintetizado |

Cada audio dura menos de 5 segundos y se recorta con `herramientas/audios.py`. Son de sus autores y se usan con
crédito, como cita en un trabajo universitario; antes de publicar el juego hay que revisar los permisos. En la patada
solo se patea un cono: no aparece la persona agredida.

## Código

| Archivo | Qué hace |
|---|---|
| `config.py` | Todos los números del juego (velocidad, vidas, tiempos) |
| `partida.py` | Las reglas. No usa pygame, por eso se puede probar sola |
| `poderes.py` | Las cajas sorpresa y lo que hace cada poder. Tampoco usa pygame |
| `dibujo_poderes.py` | Íconos, combi, caballo, billetes y baile |
| `dibujo.py` | Proyección en perspectiva, pista, personajes, efectos y pantallas |
| `historia.py` | El guion de la introducción |
| `sonidos.py` | Efectos generados con ondas, la canción y los memes de `audios/` |
| `main.py` | Ventana, teclado y cambio de escenas |
| `tests/` | Pruebas de las reglas y jugadores simulados para medir la dificultad |
| `herramientas/` | Scripts para preparar las imágenes |

La pista se dibuja con una proyección en perspectiva: un punto a distancia `z` se escala por
`FOCO / (FOCO + z)`, así lo que está al doble de lejos se ve a la mitad. Las curvas y subidas
desplazan los puntos lejanos en proporción a `z²`.

Los choques usan cajas 3D alineadas a los ejes (AABB), definidas en `config.py`: hay golpe si se cruzan a lo
ancho, a lo alto y a lo hondo. El alto del salto es el mismo que se dibuja, y con F1 se ven las cajas
proyectadas sobre la pista.

```
.venv/bin/pip install pytest
.venv/bin/python -m pytest          # pruebas de las reglas
.venv/bin/python tests/robots.py    # porcentaje de victorias según la habilidad
```

## Arte

Las figuras voxel (personajes, Alan, trenes, tanque, obstáculos y estación) se generaron con IA a
partir de referencias de estilo, sobre fondo verde. Después se recortaron con `herramientas/recortar.py`
(máscara por color y componentes conexos con OpenCV). La segunda pisada de la corredora se armó
espejando solo las piernas con `herramientas/piernas.py`. Las caras son fotos reales recortadas en
cuadrado con `herramientas/cara.py` y pegadas encima con `pygame.transform.rotozoom`, como un collage.
La vía, los rieles, la baranda del viaducto, el noticiero, las fotos, los potenciadores, las
partículas y toda la animación se dibujan con código. El fondo es una foto real de los cerros de
San Juan de Lurigancho con el viaducto de la Línea 1.

![Lluvia de tanques](docs/capturas/5-tanques.jpg)

### Fotos (Wikimedia Commons)

| Foto | Autor | Licencia |
|---|---|---|
| [Alan García, 2011](https://commons.wikimedia.org/wiki/File:20_de_Mayo_de_2011_Condecoraci%C3%B3n_al_presidente_de_la_Rep%C3%BAblica_de_Per%C3%BA,_Alan_Garc%C3%ADa_P%C3%A9rez_1_(84)_(5751855775)_(cropped).jpg) | Asamblea Nacional del Ecuador | CC BY-SA 2.0 |
| [Jaime Bayly, 2024](https://commons.wikimedia.org/wiki/File:Jaime_Bayly_(2024).jpg) | MegaTV | CC BY 3.0 |
| [Pedro Castillo Terrones](https://commons.wikimedia.org/wiki/File:Pedro_Castillo_Terrones.jpg) | Ministerio de Defensa del Perú | CC BY 2.0 |
| [Cerros de San Juan de Lurigancho y el viaducto](https://commons.wikimedia.org/wiki/File:V%C3%ADas_del_tren_desde_lejos_-_panoramio.jpg) (fondo) | G Garro | CC BY-SA 3.0 |
| [Tren de la Línea 1](https://commons.wikimedia.org/wiki/File:Line_1_of_Metro_de_Lima.jpg) | RealJamexBon | CC0 |
| Tren "Hello Kitty and Friends" (sept. 2026), referencia para el tren voxel | El Popular, foto de difusión | Prensa, uso educativo con crédito |

Los recortes `arte/sprites/cara_alan.png` y `arte/sprites/cara_bayly.png` se comparten con la misma
licencia que su foto original. El juego es una sátira sobre cómo se propaga un rumor: las frases del
escritor y del vidente son paráfrasis de lo que dijeron en público.

### Tipografías

- **Bungee** (David Jonathan Ross) para los títulos y carteles: letras de rótulo, cuadradas como los vóxeles.
- **Atkinson Hyperlegible** (Braille Institute) para diálogos y textos chicos: hecha para leerse de lejos, útil en el proyector.

Las dos tienen licencia SIL Open Font License; los archivos y sus licencias están en `arte/fuentes/`.

### Música

Durante la carrera suena «Imbéciles (Versión Completa)» de
[Tito Silva Music](https://www.youtube.com/watch?v=OOlNjG-bJLg) (`musica/imbeciles.mp3`).
Los efectos y la música del resto del juego se sintetizan en `sonidos.py`.
