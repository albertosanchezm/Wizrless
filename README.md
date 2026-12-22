# Wizardless

ARPG isométrico 2:1 al estilo Diablo. Halbert, novicio e hijo de un demonio, en una academia gótica de magia.
Sustituye al Wizrless 2D, que está archivado en `old/wizrless_2d/` (proyecto Godot propio, se puede abrir aparte).

## Arrancar

- Doble clic en `jugar.bat` (juego) o `abrir_editor.bat` (editor). Usan `%USERPROFILE%\Desktop\Godot_v4.8-stable_win64.exe`.
- Controles de la escena de prueba: WASD o stick izquierdo (8 direcciones), Espacio para lanzar.
- Demo grabable (recorrido fijo, Movie Maker):

```
Godot_v4.8-stable_win64.exe --path . --write-movie art/capturas/frames/f.png --fixed-fps 30 --quit-after 460 -- --demo
```

Motor: **Godot 4.8** (`old/wizrless_2d` sigue en 4.6.2).

## Estructura

```
project.godot            proyecto principal (Wizardless)
scenes/main.tscn         escena de prueba: sala isométrica 12x12
scripts/main.gd          monta la sala por código (TileMapLayer iso, Y-sort, cámara, personajes)
assets/
  characters/halbert/    hojas idle/walk/cast (8 dir x 8 fotogramas), halbert.tres, halbert_sheets.json
  characters/soldier/    hojas idle/walk/thrust, soldier.tres, soldier_sheets.json
  environment/claustro/  losas (rombo 256x128, 3 variantes + atlas), muros bajos u/v, iso_props.json
  props/                 brasero.png
art/        (ignorado por Godot) fuentes: .glb/.blend, concepts y pruebas de fase 0, capturas, prototipo iso_test
tools/      (ignorado por Godot) pipeline de arte (tools/artgen) y el generador 2D antiguo (tools/comfyui)
docs/engine-reference/   notas de API de Godot 4.4-4.6 (falta 4.7-4.8)
old/        (ignorado por Godot) Wizrless 2D completo: proyecto, escenas, scripts, assets, addons, GDD, ADR, producción
```

`AnimatedSprite2D.offset` de cada personaje está en `godot_offset` de su `*_sheets.json` (pies en el origen del nodo).
Escala común: 115 px por unidad del mundo; Halbert mide ~230 px.

## Pipeline de arte (tools/artgen)

1. **Concept** (Flux dev): `python tools/artgen/phase0/concept_char.py "<descripción>" --name <id> --server http://127.0.0.1:8189`
   (vale también ComfyUI Desktop en :8000). Salida en `art/phase0/`.
2. **Imagen → 3D** (Pixal3D / TRELLIS.2 en la ComfyUI de D:):
   arrancar el servidor
   ```
   cd D:\ComfyUI_trellis
   .venv\Scripts\python.exe main.py --listen 127.0.0.1 --port 8189 --extra-model-paths-config extra_model_paths.yaml --disable-dynamic-vram
   ```
   y luego `python tools/artgen/phase0/to_3d.py art/phase0/<concept>.png --name <id> --model pixal3d` → `art/source/phase0/<id>_pixal3d.glb`.
3. **Rig**: `blender -b --factory-startup -P tools/artgen/blender/rig_humanoid.py -- --input <glb> --config tools/artgen/blender/configs/<id>.json --out art/source/phase0/<id>_rigged.blend`
4. **Animaciones**: `blender -b <id>_rigged.blend -P tools/artgen/blender/anims_humanoid.py -- --frames 8 --anims idle,walk,cast,thrust --save`
5. **Render 8 direcciones**: `blender -b --factory-startup -P tools/artgen/blender/render_iso.py -- --blend <rigged.blend> --anims idle,walk,cast --frames 8 --out-dir assets/characters/<id> --name <id> --ppu 115 --res 640`
6. **Godot**: `python tools/artgen/sprites_export.py assets/characters/<id>/<id>_sheets.json` → `<id>.tres` + GIF de vista previa.

Entorno (suelo, muros, props .glb) con la misma cámara y escala:
`blender -b --factory-startup -P tools/artgen/blender/tiles_iso.py -- --out-dir assets/environment/claustro --variants 3 --walls --prop <glb>:<nombre>:<altura>:<tilt>`

Blender 5.3.1 portable: `D:\Blender\blender-5.3.1-windows-x64\blender.exe`.
