# Wizardless (isométrico, archivado)

> Archivado el 2026-12-22 al pasar a vista lateral. Proyecto Godot completo: se abre con `jugar.bat` /
> `abrir_editor.bat` de esta carpeta. Las rutas de abajo son relativas a `old/wizardless_iso/`.

ARPG isométrico 2:1 al estilo Diablo. Halbert, novicio e hijo de un demonio, en una academia gótica de magia.
Sustituye al Wizrless 2D, que está archivado en `old/wizrless_2d/` (proyecto Godot propio, se puede abrir aparte).

## Arrancar

- Doble clic en `jugar.bat` (juego) o `abrir_editor.bat` (editor). Usan `%USERPROFILE%\Desktop\Godot_v4.8-stable_win64.exe`.
- Prueba de combate (Refectorio): tres oleadas de la Orden (novicios; acólitos de Sal + familiares; centinela +
  novicios + familiares). Halbert tiene 100 de vida; todos los ataques enemigos avisan antes (línea o círculo en
  el suelo, brillo) y se evitan moviéndose. Al caer, reaparece a los 2 s con la sala reiniciada.
- Controles: WASD / stick izquierdo = mover; apuntar con el cursor (stick derecho).
  Teclas 1/2/3 equipan Sal / Áurum / Azufre (máx. 2; la tercera sustituye a la más antigua).
  1 arma (100 %): clic izq. = básico, clic der. = potente. 2 armas (60 % cada una): clic izq./der. = básicos de
  arma 1/2, Q/E = potentes. Mando: RT/LT básicos, RB/LB potentes. R = reiniciar el encuentro, Tab = grimorio.
  Espacio queda libre (esquiva). Registro: `%APPDATA%\Godot\app_userdata\Wizardless\combat_log.csv` (golpes dados
  y recibidos —objetivo `halbert`, columna reacción = `de_<enemigo>`—, muertes y oleadas).
- Demo grabable (piloto automático que juega las tres oleadas con dos armas, Movie Maker):

```
Godot_v4.8-stable_win64.exe --path . --write-movie art/capturas/frames/f.png --fixed-fps 30 --quit-after 1800 -- --demo-refectorio
```

Motor: **Godot 4.8** (`old/wizrless_2d` sigue en 4.6.2).

## Estructura

```
project.godot            proyecto principal (Wizardless)
scenes/main.tscn         escena de prueba: sala isométrica 12x12
scripts/main.gd          monta la sala por código (TileMapLayer iso, Y-sort, cámara, personajes) y controla a Halbert
scripts/combat/          combate: WeaponData, AttackData, StatusData + StatusEffects, ReactionData + Combat (tabla de
                         reacciones, Alma, grimorio, registro), Projectile, FrostWall, EmberMine, AshDissolve, Vfx, Iso;
                         enemigos: EnemyData + EnemyAttackData (datos), EnemyAI (IA común), Enemy, Telegraph (avisos);
                         Hero (vida de Halbert), Encounter (oleadas), DemoBot (piloto de la demo)
scripts/hud.gd           vida y estados de Halbert, oleada, armas equipadas (iconos, teclas, enfriamientos), Alma,
                         rótulos de reacción y de oleada, pantalla de muerte, grimorio
data/weapons/            armas (rama + básico + potente); data/attacks/ ataques; data/status/ estados;
data/reactions/          reacciones (estado previo + rama del golpe -> efecto)
data/enemies/            tipos de enemigo (EnemyData); data/enemy_attacks/ sus ataques con aviso (EnemyAttackData)
shaders/entity.gdshader  destello, tinte de estado y disolucion en cenizas (respeta la sombra horneada)
assets/
  characters/halbert/    hojas idle/walk/cast (8 dir x 8 fotogramas), halbert.tres, halbert_sheets.json
  characters/soldier/    hojas idle/walk/thrust/hit/death (centinela), soldier.tres, soldier_sheets.json
  characters/novice/     novicio y acolyte/ acólito de Sal: modelo de Halbert con túnica propia (render_iso.py --recolor)
  characters/familiar/   familiar de la Orden, lechuza de cristal y luz (tools/artgen/blender/familiar.py)
  environment/claustro/  losas (atlas de rombos 256x128), muros por lado y columna (cloister_kit.py), cloister.json,
                         mesa larga del refectorio (refectory_kit.py), refectory.json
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
5. Enemigo: `data/enemies/<id>.tres` (EnemyData: sprite, vida, velocidad, banda de distancia, ataque, escudo,
   estado permanente, huida, frases) y su ataque `data/enemy_attacks/<id>.tres` (EnemyAttackData: `kind`
   projectile / wave / burst, aviso en s y forma line / circle / glow, daño, alcance, estado, golpe fuerte). Se
   registra en `ENEMY_TYPES` de main.gd y se usa en `WAVES`. La conducta (EnemyAI) es común a todos.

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
