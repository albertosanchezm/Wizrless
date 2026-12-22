# Wizardless

ARPG isométrico 2:1 al estilo Diablo. Halbert, novicio e hijo de un demonio, en una academia gótica de magia.
Sustituye al Wizrless 2D, que está archivado en `old/wizrless_2d/` (proyecto Godot propio, se puede abrir aparte).

## Arrancar

- Doble clic en `jugar.bat` (juego) o `abrir_editor.bat` (editor). Usan `%USERPROFILE%\Desktop\Godot_v4.8-stable_win64.exe`.
- Controles de la prueba de alquimia: WASD / stick izquierdo = mover; apuntar con el cursor (stick derecho).
  Teclas 1/2/3 equipan Sal / Áurum / Azufre (máx. 2; la tercera sustituye a la más antigua).
  1 arma (100 %): clic izq. = básico, clic der. = potente. 2 armas (60 % cada una): clic izq./der. = básicos de
  arma 1/2, Q/E = potentes. Mando: RT/LT básicos, RB/LB potentes. R = reaparecer enemigos, Tab = grimorio.
  Espacio queda libre (esquiva). Registro de golpes: `%APPDATA%\Godot\app_userdata\Wizardless\combat_log.csv`.
- Demo grabable (recorrido fijo, Movie Maker):

```
Godot_v4.8-stable_win64.exe --path . --write-movie art/capturas/frames/f.png --fixed-fps 30 --quit-after 1060 -- --demo-alchemy
```

Motor: **Godot 4.8** (`old/wizrless_2d` sigue en 4.6.2).

## Estructura

```
project.godot            proyecto principal (Wizardless)
scenes/main.tscn         escena de prueba: sala isométrica 12x12
scripts/main.gd          monta la sala por código (TileMapLayer iso, Y-sort, cámara, personajes) y controla a Halbert
scripts/combat/          combate: WeaponData, AttackData, StatusData + StatusEffects, ReactionData + Combat (tabla de
                         reacciones, Alma, grimorio, registro), Projectile, FrostWall, EmberMine, Enemy, AshDissolve, Vfx, Iso
scripts/hud.gd           armas equipadas (iconos, teclas, enfriamientos), Alma, rótulo de reacción, grimorio
data/weapons/            armas (rama + básico + potente); data/attacks/ ataques; data/status/ estados;
data/reactions/          reacciones (estado previo + rama del golpe -> efecto)
shaders/entity.gdshader  destello, tinte de estado y disolucion en cenizas (respeta la sombra horneada)
assets/
  characters/halbert/    hojas idle/walk/cast (8 dir x 8 fotogramas), halbert.tres, halbert_sheets.json
  characters/soldier/    hojas idle/walk/thrust, soldier.tres, soldier_sheets.json
  environment/claustro/  losas (atlas de rombos 256x128), muros por lado y columna (cloister_kit.py), cloister.json
  props/                 brasero.png
  vfx/crystal/           lanza, esquirlas, coraza e icono de cristal (tools/artgen/blender/vfx_crystal.py)
  ui/icons/              iconos de ataque del HUD (tools/artgen/icons_combat.py)
art/        (ignorado por Godot) fuentes: .glb/.blend, concepts y pruebas de fase 0, capturas, prototipo iso_test
tools/      (ignorado por Godot) pipeline de arte (tools/artgen) y el generador 2D antiguo (tools/comfyui)
docs/engine-reference/   notas de API de Godot 4.4-4.6 (falta 4.7-4.8)
old/        (ignorado por Godot) Wizrless 2D completo: proyecto, escenas, scripts, assets, addons, GDD, ADR, producción
```

`AnimatedSprite2D.offset` de cada personaje está en `godot_offset` de su `*_sheets.json` (pies en el origen del nodo).
Escala común: 115 px por unidad del mundo; Halbert mide ~230 px.

## Añadir ataques, armas y reacciones

1. Ataque: `data/attacks/<id>.tres` (AttackData). `kind` elige el comportamiento: projectile, beam, pierce_beam,
   cone, wall, mine (main.gd → `_release_attack`). Daño, enfriamiento, alcance, carga, estado que aplica, Alma, icono.
2. Arma: `data/weapons/<id>.tres` (WeaponData): rama, color, ataque básico y potente; se registra en `WEAPONS` de main.gd.
3. Estado: `data/status/<id>.tres` (StatusData): acumulaciones, duración, ralentización, inmovilización, daño por
   segundo que se acelera, bonificación al siguiente golpe, tinte y partículas. `StatusEffects` lo gestiona.
4. Reacción: `data/reactions/<id>.tres` (ReactionData): estado previo + rama del golpe → efecto (prism, powder,
   calcination), multiplicador, radio, empuje, cadena, rompe escudos, Alma, colores, descripción del grimorio.
   El orden importa: la pareja inversa no reacciona. Un efecto nuevo se añade en `Combat._react`.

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
