# Wizardless

ARPG isométrico 2:1 al estilo Diablo. Halbert, novicio e hijo de un demonio, en una academia gótica de magia.
Sustituye al Wizrless 2D, que está archivado en `old/wizrless_2d/` (proyecto Godot propio, se puede abrir aparte).

## Arrancar

- Doble clic en `jugar.bat` (juego) o `abrir_editor.bat` (editor). Usan `%USERPROFILE%\Desktop\Godot_v4.8-stable_win64.exe`.
- Controles de la prueba de combate: WASD / stick izquierdo = mover; clic izquierdo (o gatillo derecho) = Lanza de
  cristal hacia el cursor (stick derecho); R = reaparecer soldados. Espacio queda libre (esquiva).
- Demo grabable (recorrido fijo, Movie Maker):

```
Godot_v4.8-stable_win64.exe --path . --write-movie art/capturas/frames/f.png --fixed-fps 30 --quit-after 630 -- --demo
```

Motor: **Godot 4.8** (`old/wizrless_2d` sigue en 4.6.2).

## Estructura

```
project.godot            proyecto principal (Wizardless)
scenes/main.tscn         escena de prueba: sala isométrica 12x12
scripts/main.gd          monta la sala por código (TileMapLayer iso, Y-sort, cámara, personajes) y controla a Halbert
scripts/combat/          combate: AttackData, StatusData + StatusEffects (estados genéricos), Projectile, Enemy, AshDissolve, Vfx, Iso
scripts/hud.gd           icono del ataque con su enfriamiento
data/attacks/            ataques como datos (crystal_lance.tres); data/status/ estados (cristalizado.tres)
shaders/entity.gdshader  destello, tinte de estado y disolucion en cenizas (respeta la sombra horneada)
assets/
  characters/halbert/    hojas idle/walk/cast (8 dir x 8 fotogramas), halbert.tres, halbert_sheets.json
  characters/soldier/    hojas idle/walk/thrust, soldier.tres, soldier_sheets.json
  environment/claustro/  losas (atlas de rombos 256x128), muros por lado y columna (cloister_kit.py), cloister.json
  props/                 brasero.png
  vfx/crystal/           lanza, esquirlas, coraza e icono de cristal (tools/artgen/blender/vfx_crystal.py)
art/        (ignorado por Godot) fuentes: .glb/.blend, concepts y pruebas de fase 0, capturas, prototipo iso_test
tools/      (ignorado por Godot) pipeline de arte (tools/artgen) y el generador 2D antiguo (tools/comfyui)
docs/engine-reference/   notas de API de Godot 4.4-4.6 (falta 4.7-4.8)
old/        (ignorado por Godot) Wizrless 2D completo: proyecto, escenas, scripts, assets, addons, GDD, ADR, producción
```

`AnimatedSprite2D.offset` de cada personaje está en `godot_offset` de su `*_sheets.json` (pies en el origen del nodo).
Escala común: 115 px por unidad del mundo; Halbert mide ~230 px.

## Añadir un ataque

1. Crear `data/attacks/<id>.tres` (AttackData): daño, enfriamiento, velocidad, alcance, altura, estado que aplica,
   texturas de proyectil/esquirlas e icono. Sin escena propia usa el proyectil recto genérico; para otro
   comportamiento (arco, área, rayo) se asigna `projectile_scene` con un nodo que tenga `setup(attack, arena, pos, dir)`.
2. Si aplica un estado nuevo, crear `data/status/<id>.tres` (StatusData): acumulaciones, duración, ralentización por
   acumulación, inmovilización al máximo, tinte. `StatusEffects` lo gestiona en cualquier entidad.
3. Asignarlo en `main.gd` (`attack`); el HUD toma el icono.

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
