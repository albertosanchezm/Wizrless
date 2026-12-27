# Editar las salas en el editor

El nivel de la escuela está pasando de un archivo de datos (`data/levels/escuela_fase1.json`) a escenas de Godot:
una por sala en `scenes/salas/<id>.tscn` y la del nivel, `scenes/nivel_escuela.tscn`, que las coloca en su sitio.
**Por ahora solo N1 (el dormitorio) está convertida**: lo que guardes en su escena es lo que sale en el juego; el
resto del nivel sigue saliendo del json hasta convertirlo.

Las escenas son tuyas: ningún generador las escribe. El conversor (`scripts/herramientas/convertir_salas.gd`) solo
crea las salas que aún no tienen escena, y nunca toca una que ya exista.

## Abrir una sala

En el panel **Sistema de archivos**, doble clic en `scenes/salas/N1.tscn` (o en `scenes/nivel_escuela.tscn` para
verlas todas en su sitio). El recuadro amarillo es el interior de la sala, con su nombre.

## Qué hay dentro

| Nodo | Qué es | Cómo se edita |
|---|---|---|
| **N1** (raíz) | id, nombre, planta, tipo (interior/exterior/paso), secreta, tamaño en casillas, parallax, visible en el mapa | Inspector |
| **Fondo** | el dibujo de la sala, solo de guía | no se usa al jugar |
| **Muros** | casillas de piedra del interior | selecciona el nodo y pinta con la pestaña **TileMap** de abajo (tile de piedra); borra con clic derecho |
| **Plataformas** | repisas que se atraviesan desde abajo | igual, con el tile de repisa |
| **Muebles** | cada mueble del kit; su posición es el pie | arrástralo; en el inspector, `pieza` (1D cama, 2C escritorio, 4A baúl...), `volteado`, `repisa` |
| **Puertas** | puertas que abre Halbert (`docs/editar_puertas.md`) | arrastra; `id`, `abierta` |
| **Velas** | copia de las velas de la sala | ver «Velas» abajo |
| **Salidas** | huecos del borde y la sala a la que llevan (para el mapa) | `tamano`, `lado`, `destino`, `clase` |
| Piezas, Enemigos, Altares, Secretos, Emboscada | vacíos en N1 | se llenarán al convertir las demás salas |

Para que los muebles caigan en casilla exacta, activa **Ajuste a la cuadrícula** (icono del imán, paso 64).
Guarda con **Ctrl+S**; el juego lee la escena al empezar la partida.

## Velas

Mientras no digas otra cosa, el juego sigue leyendo las velas de `scenes/velas_escuela.tscn` (tu escena de velas;
guía `docs/editar_velas.md`). Las de la sala son una copia exacta para cuando se pase a leerlas de aquí.

## Volver al nivel de antes

En `scripts/ajustes.gd`, `nivel_escenas = false` vuelve a montar todo desde el json. Para una prueba sin tocar
nada, la variable de entorno `NIVEL=json`.

## Comprobar que todo cuadra

```
Godot --headless --path . --script res://scripts/herramientas/comparar_nivel.gd
```

Compara casilla a casilla y mueble a mueble el nivel del json y el de las escenas. Dice «EQUIVALENTE» si no has
cambiado nada; si has editado, lista lo que difiere (eso es lo esperado).
