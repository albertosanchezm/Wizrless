# Puertas que abre Halbert

La puerta es la escena reutilizable `scenes/props/puerta.tscn` (script `scripts/props/puerta.gd`, dibujo
`tools/artgen/pixel/puerta.py`). Marco de piedra con arco rebajado y hoja de madera con herrajes; ocupa 3 casillas
de ancho y 5 de alto (la de arriba es el tímpano, macizo siempre; la hoja tapa las 4 de abajo).

- **Abrir**: la misma acción que los altares: **W** o **F** (o el botón **Y** del mando), de pie y al lado. Cuando
  se puede, el tirador brilla un poco (sin textos). Se abre en 0,4 s y se queda abierta.
- **Cerrada** bloquea a Halbert, a los enemigos y a los proyectiles; **abierta**, nada. Nunca se cierra sola.
- **Partida**: se guarda en el altar con las demás cosas del nivel (`"puertas"`: ids abiertas). Al reaparecer tras
  morir sigue como estaba.
- **Inspector**: `id` (único en el nivel), `abierta` (estado al empezar) y `variante` (de momento, madera).

## Dónde están

Hoy el nivel aún se monta desde `data/levels/escuela_fase1.json`, clave `"puertas"`:

```json
"puertas": [{"id": "N1-N2", "pos": [88, 28], "abierta": false}]
```

`pos` es la casilla del pie izquierdo del marco, en el suelo del paso (la hoja queda en la columna `x + 1`). Solo
hay una, entre el dormitorio N1 y el corredor N2. Cuando el nivel pase a escenas (`docs/editar_salas.md`), la
puerta será un nodo más de la sala que se arrastra en el editor.

## Recorridos del piloto

Los recorridos sin el paso `{"interact": false}` abren las puertas (y usan los altares) al pasar, como antes. Con
`{"interact": false}` la puerta bloquea; `{"interact": true}` es pulsar la tecla. `{"abre_puerta": "N1-N2"}` la abre
directamente y `{"empuja": s, "dir": 1}` anda contra ella y apunta dónde se queda Halbert.
