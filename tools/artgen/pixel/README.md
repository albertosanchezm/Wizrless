# Pipeline de pixel art por piezas (cutout)

Genera animaciones nuevas en pixel art a partir de **un solo sprite de referencia** de un personaje. El estilo, las
proporciones, la paleta y el contorno se conservan porque cada fotograma se compone con los píxeles de la
referencia: no se pinta nada nuevo salvo lo que se pide a propósito (botas, brazo que apunta, capas del alma).
Funciona sin GPU: tarda unos 6 s para las 32 animaciones de Halbert.

```
python tools/artgen/pixel/halbert_anims.py                 # Halbert completo
python tools/artgen/pixel/halbert_anims.py --only run,idle --no-gif
```

## Cómo funciona (`cutout.py`)

1. **Rig** (`<personaje>_rig.json`): la celda de referencia, la celda de salida (puede ser mayor; los pies quedan
   alineados abajo), el pivote de los pies, el color de contorno y las **piezas**. Cada pieza es un polígono o
   rectángulo sobre la referencia, con su pivote (articulación), su padre en la jerarquía y su orden de dibujo
   (z). Los píxeles se reparten por orden: cada uno va a la primera pieza que lo contiene. Las telas (falda,
   capa) llevan `warp` (fila de inicio, centro y semiancho) para deformarse por filas.
2. **Poses**: cada fotograma es un diccionario por pieza con `dx`, `dy`, `rot` (grados; + = horario = inclinarse
   hacia delante si mira a la derecha), `sx`, `sy`, `z` y, en las telas, `shear` (cizalla del bajo en px), `flare`
   (vuelo a cada lado en px) y `tuck` (recogido 0-1). Claves especiales: `_root` (todo el personaje, con su
   `pivot`), `_feet` (botas de 3x2 bajo la túnica) y `_hide` (piezas ocultas).
3. **Render**: transformación inversa por píxel de destino con muestreo **RotSprite** (Scale2x tres veces y
   vecino más cercano), así que los giros no crean colores nuevos ni emborronan.
4. **Postproceso**: paleta exacta extraída de la referencia, limpieza de píxeles sueltos y de contorno huérfano,
   y contorno de 1 px donde el corte o el giro lo perdió.
5. **Consistencia** (`metrics.json`): IoU de la silueta con el fotograma anterior y distancia del histograma de
   colores con la referencia. Si un fotograma baja de 0,6 de IoU o pasa de 0,35 de distancia, el script lo lista
   en «revisar». Es normal en saltos grandes, como una voltereta o un giro.
6. **Salida**: una hoja por animación (nativa en `art/pixel/<personaje>/` y x4 en `assets/characters/<personaje>/`),
   `SpriteFrames` de Godot (`.tres`), `*_side.json` (pivote, `godot_offset`, fps, bucles y brazo), hoja de
   contacto y GIF por animación.

## Para otro personaje

1. Elige la celda de referencia: la pose quieta más neutra, de perfil o 3/4, con los brazos separados del cuerpo
   si se van a animar.
2. Copia `halbert_rig.json` y dibuja las piezas. Revisa las máscaras con `Rig(...).parts[n]["mask"]`.
   - Las piezas que giran necesitan algo de píxel «de sobra» bajo la junta: solapa un poco los polígonos o
     deja que el contorno lo cierre.
   - Lo que la referencia no tiene (pies, una mano escondida) se dibuja a mano en código, como `_boot`.
3. Copia `halbert_anims.py`: cambia `ANIMS` (nombre, función de poses, fotogramas, bucle, fps y si lleva el
   brazo en el cuerpo) y, si hace falta, `VARIANTS` (recolores) y las capas extra.
4. Ejecuta el script, mira `contact_sheet.png` y los GIF, ajusta las poses y repite.

## Límites

- No inventa vistas: si la referencia está en 3/4, todo sale en 3/4. Las poses extremas (voltereta, nadar,
  picado) son giros del mismo dibujo.
- Las piernas no existen en el Halbert original: correr se lee por la túnica, las botas y la capa.
- Las deformaciones fuertes (sx o sy lejos de 1) duplican o pierden filas: se notan en `land` y `turn`.
- Alternativas valoradas:
  - IA condicionada por pose (Flux.2 Klein más la referencia): da más variedad, pero no garantiza la paleta ni la
    consistencia entre fotogramas, y necesita la GPU.
  - Render 3D pixelizado (`pixelize.py`): proporciones realistas que no casan con el sprite.

## Ficheros

- `cutout.py`: motor (rig, RotSprite, postproceso, métricas, hojas, GIF, `.tres`).
- `halbert_rig.json`, `halbert_anims.py`: Halbert.
  - 32 animaciones. Las 7 `*_baston` son las de ir sin atacar, con el báculo apoyado: `_baston` en la pose dice dónde
    va la punta (`tip`, `lift`) y la mano (`hand`), y la manga la sigue. Al andar, la punta no patina.
  - Brazo con báculo en 13 ángulos (de −90° a +90°).
  - Formas blanca y negra del Paso.
  - Capas del alma: ojos y grietas en hojas aparte; la sombra desfasada la hace Godot.
- `pixel_kit.py`: el resto del kit del lateral (novicio, tiles, fondos, pilar). Su apartado `halbert` es la
  versión anterior, que ya no se usa.
- `pixelize.py`: pixelizar renders de Blender (alternativa descartada para Halbert).
