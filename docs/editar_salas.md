# Editar las salas en Godot

Cada sala es una escena: `scenes/salas/escuela/<id>.tscn` (N1, K2, S1...). `scenes/nivel_escuela.tscn` las coloca en su sitio.
Hay una carpeta por nivel dentro de `scenes/salas/`; la de este es `escuela/`. **Lo que guardas ahí es lo que sale en el juego.** Las escenas son tuyas: ningún generador las escribe.

Godot 4.8 tiene parte de los menús sin traducir; aquí van con el nombre que salen.

## Una sola vez: la rejilla

1. Con una sala abierta en **2D**, pulsa los tres puntos junto a los imanes (**Snapping Options**) →
   **Configure Snap...**
2. En **Grid Step** pon **32** y **64**, y acepta. Se queda guardado para el proyecto.
3. **Mayús+G** enciende o apaga la rejilla. Con ella, los muebles caen a media casilla en horizontal y siempre a
   ras de casilla en vertical (una casilla = 64 = 16 px del juego).

## Abrir una sala

En **FileSystem**, doble clic en `scenes/salas/escuela/K2.tscn`. La sala empieza en la esquina de arriba a la izquierda de la
vista; aleja con la **rueda del ratón** para verla entera y muévete con el **botón central**.

## Mover, borrar, añadir

- **Mover:** clic en el mueble, enemigo o pieza y arrastra. El punto que cuenta es el pie.
- **Dos cosas en el mismo sitio:** **Alt + clic derecho** da la lista de lo que hay debajo; o elígelo en **Scene**.
- **Borrar:** clic y **Supr**. **Deshacer:** Ctrl+Z.
- **Añadir:** clic en uno parecido, **Ctrl+D**, arrástralo y cambia `Pieza` (o `Tipo`, en los enemigos) en
  **Inspector**.
- **Vidrieras** (N3, grupo **Vidrieras**): se arrastran y se duplican igual; en `Motivo` se elige la escena (maestro,
  alambique, libro o sello). Para otra sala, arrastra a ella `scenes/props/vidriera.tscn`.
- **Zonas, salidas y secretos** (los rectángulos de color) se cogen por su **etiqueta**.
- **Zona secreta que no se ve hasta entrar**: en su nodo de **Secretos**, dentro de `Datos`, `oculta` = true (así está el
  desván de N2). Sin ella, la sala queda a la vista. Si la ficha no tiene `paso`, se entra por una
  puerta de fondo (docs/editar_puertas.md).
- **Guardar:** Ctrl+S. El juego lee las escenas al empezar la partida.

## Pintar muros y plataformas

1. En **Scene**, clic en **Muros** o en **Plataformas**. Tienen candado para que no se arrastren sin querer; se
   pintan igual.
2. Abajo, pestaña **TileMap**. A la izquierda elige `muros.png` para Muros o `plataformas.png` para Plataformas.
3. Clic en una piedra de la lámina y pinta con el **botón izquierdo**. Con el **derecho** borras.

Vale cualquier piedra: el juego pone la que toca a cada sala. Cuenta el nodo: lo pintado en Muros es macizo y lo
pintado en Plataformas se atraviesa desde abajo.

## Qué hay en cada sala

| Nodo | Qué es |
|---|---|
| **Fondo** | el dibujo de la sala, solo de guía; con candado |
| **Muros**, **Plataformas** | las casillas |
| **Muebles**, **Piezas** | `Pieza` dice cuál es (1D cama, 2C escritorio, tonel, horno...) |
| **Enemigos** | `Tipo`; `Oleada` -1 = desde el principio, 0 a 3 = oleada de la emboscada; `Patrulla` = casillas que recorre a cada lado (0 = toda su plataforma) |
| **Puertas** | las que abre Halbert (`docs/editar_puertas.md`) |
| **Altares**, **Decorado**, **Dialogos**, **Secretos** | altares, curaciones, adornos, notas, muros falsos |
| **Salidas** | a qué sala lleva cada hueco (para el mapa) |
| **Velas** | se arrastran como los muebles; cuenta el pie (`docs/editar_velas.md`) |

## Mover una sala entera

El primer nodo de la sala (la raíz) va siempre en (0, 0): si lo mueves, sale el aviso amarillo y no cambia nada en
el juego. El sitio de la sala se cambia en `scenes/nivel_escuela.tscn`: elige la sala en **Scene**, quítale el
candado y cambia su posición de 64 en 64. Los pasos entre salas son nodos aparte de esa escena (grupo **Pasos**).

Un hueco cerrado con **Oculto** marcado en el inspector no existe en el juego: ahí sigue habiendo muro. Así está el
de la biblioteca, a la izquierda de N1 (grupos **Cerrados** y **Cierres**). Para abrirlo, quita **Oculto** en los dos nodos
y borra en N1 las cinco piedras de **Muros** que lo tapan.

## Comprobar o volver atrás

Guarda antes las escenas. Son dos archivos de la carpeta del proyecto, con doble clic; ninguno cambia tus escenas.

- **`comprobar_escuela.bat`**: dice si la sala se puede recorrer. Avisa, con la sala y la casilla, de enemigos o
  altares que flotan o a los que no se llega, plataformas inalcanzables, sitios sin vuelta y secretos que se abren
  antes de tiempo. La casilla se cuenta desde la esquina de la sala: casilla 5, 9 = posición (5 × 64, 9 × 64).
- **`mapa_escuela.bat`**: saca el mapa de salas y salidas (`data/mapa_escuela.json` y el esquema
  `docs/captures/mapa_escuela.png`) y los datos que usan los generadores de fondos. Avisa si una salida no casa con
  la sala vecina.

Al jugar en modo repaso (`repaso = true` en `scripts/ajustes.gd`, como está ahora) los enemigos empiezan quitados:
pulsa **J** para verlos.

Para comparar con el nivel de partida:

```
Godot --headless --path . --script res://scripts/herramientas/comparar_nivel.gd
```

Dice «EQUIVALENTE» si las salas están como en el json de partida; si has editado, lista lo que has cambiado, que es
lo normal. Para jugar con el nivel de antes: `nivel_escenas = false` en `scripts/ajustes.gd`.
