# Prototipo iso_test — vista isométrica 2:1

**Estado:** en curso (fase 0d del pipeline de arte, 2026-12-22)

## Hipótesis

Los sprites prerenderizados en Blender (personajes rigged + suelo, muros y props con la misma cámara, luz y
escala de 115 px/unidad) encajan en una sala isométrica de Godot sin retoques: la escala es coherente, el
Y-sort ordena bien a los personajes frente a muros y props, y el suelo en losas no muestra costuras.

## Cómo ejecutarlo

Proyecto Godot independiente (no es parte del `project.godot` de Wizrless). Godot 4.6.2:

```
Godot_v4.6.2-stable_win64.exe --path prototypes/iso_test
```

- WASD o stick izquierdo: mover a Halbert (8 direcciones). Espacio: lanzar.
- Demo grabable (ruta fija, guarda `capturas/captura.png` en el fotograma 150):

```
Godot_v4.6.2-stable_win64.exe --path prototypes/iso_test --write-movie capturas/frames/f.png --fixed-fps 30 --quit-after 460 -- --demo
```

## Contenido

- `scripts/main.gd`: monta todo por código (TileSet isométrico 256x128 con 3 variantes de losa, sala 12x12,
  muros bajos en los dos lados del fondo, 2 braseros, Halbert controlable, soldado quieto y soldado patrullando,
  cámara que sigue, penumbra + luz cálida en los braseros).
- `assets/`: copias de los sprites de `assets/sprites/ai/phase0/` (mismas rutas, para que los `.tres` resuelvan).
- `capturas/`: `captura.png`, `escena_iso.mp4`, `escena_iso.gif`, `frames/` (fotogramas de Movie Maker).

## Hallazgos (provisionales)

- Escala coherente entre Halbert, soldado, losas (rombo 256x128 = cuadrado de 1.574 u) y muros.
- Y-sort correcto con pivote en los pies (`AnimatedSprite2D.offset` del json de cada personaje).
- La junta de mortero en el borde de cada tile marca demasiado la rejilla; falta sombra de contacto bajo los pies.
