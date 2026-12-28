# Puertas que abre Halbert

La puerta es la escena reutilizable `scenes/props/puerta.tscn` (script `scripts/props/puerta.gd`, dibujo
`tools/artgen/pixel/puerta.py`). Va en el grueso del muro y se ve de canto; al abrirse gira y la hoja queda pegada a la
pared del fondo del paso. Ocupa 3 casillas de ancho y 5 de alto: la de arriba pasa a ser muro (el dintel) y la hoja
tapa las 4 de abajo.

- **Abrir**: con el botón de la pared. Halbert lo pulsa con la misma acción que los altares: **W** o **F** (o el botón
  **Y** del mando), de pie junto al botón o a la hoja. Cuando se puede, el botón brilla y sale la tecla sobre su
  cabeza. La puerta se queda abierta.
- **Mover el botón**: en la sala, clic derecho en la puerta, **Editable Children**, y se arrastra el nodo `Boton`.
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
