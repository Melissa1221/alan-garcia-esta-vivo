# No voltees

Juego en PyGame para 1 o 2 jugadores, sobre la frase "Tres personas hacen un tigre" (CC431, GameJam 2026-2).

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

- **Jugador 1 (ella):** ← → cambia de carril, ↑ salta. Junta 3 pruebas y mantén ESPACIO para voltear.
- **Jugador 2 (el tigre):** A D cambia de carril, W salta, S ataca. También choca: si choca, se marea.
- Azul ayuda a ella, naranja ayuda al tigre, verde es prueba.
- P: pantalla completa. ESC: pausa.

| Archivo | Que hace |
|---|---|
| `config.py` | Todos los numeros de la dificultad |
| `partida.py` | Las reglas, sin dibujar nada |
| `dibujo.py` | La perspectiva y los dibujos |
| `sonidos.py` | Fabrica los efectos y la música con ondas |
| `main.py` | Ventana, teclas y pantallas |
| `tests/` | Pruebas de las reglas (`pip install pytest` y `python -m pytest`). `python tests/robots.py` mide la dificultad |
