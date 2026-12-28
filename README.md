# Wizardless

Metroidvania lateral en **pixel art moderno**. Halbert, novicio e hijo de un demonio, recorre una academia gótica
de magia: corre, salta y apunta el báculo en cualquier ángulo. Diseño: `docs/replanteamiento-2D.md`.

Proyectos anteriores (cada uno se abre aparte; Godot no los importa desde aquí):
- `old/wizardless_iso/`: el ARPG isométrico (M1-M3: combate de tres armas, Refectorio). De ahí sale el combate.
- `old/wizrless_2d/`: el Wizrless 2D original (Godot 4.6.2). De ahí salen Halbert, el fondo lejano y la paleta.

## Arrancar

- Doble clic en `jugar.bat` (juego) o `abrir_editor.bat` (editor). Usan `%USERPROFILE%\Desktop\Godot_v4.8-stable_win64.exe`.
- Sala de prueba del Claustro (M1 lateral): suelo, muros, repisas a varias alturas (las de madera se atraviesan
  desde abajo), un hueco, bloques, una escalera de repisas y una cornisa alta a la que solo se llega con el pilar.
  Dos novicios quietos de maniquí (reaparecen a los 2,5 s).
- Controles: A/D o stick izq. = correr; Espacio / A = saltar (altura variable, coyote time y buffer de 0,1 s);
  S + Espacio = bajar de una repisa; ratón o stick der. = apuntar. Sin atacar, Halbert lleva el
  báculo de bastón; con un botón de ataque pulsado lo pone en posición de disparo y no avanza, y dispara al soltarlo (A/D solo le giran; en
  el aire conserva la inercia del salto).
  Con 1 arma: clic izq. = Lanza de cristal; clic der. = Muro de escarcha (pilar de cristal que brota del suelo
  donde apuntas: para proyectiles, cristaliza y **es plataforma 4 s**). 1/2/3 equipan Sal / Áurum / Azufre (los
  ataques de Áurum y Azufre aún no están pasados a lateral). R = empezar de nuevo, Tab = grimorio.
- Altares: W, F o Y de rodillas ante uno = curar, fijar la reaparición y guardar en `user://partida.json`; al abrir
  el juego se sigue desde el último. R empieza de cero sin borrar la partida (se sobrescribe en el próximo altar).
  Reglas y valores: `scripts/level_altars.gd` y `scripts/ajustes.gd` (`altar_*`, `guardar_partida`).
- Demo grabable (piloto automático, Movie Maker). Graba al tamaño de la ventana: para 1080p, poner antes
  `window_width_override=1920` y `window_height_override=1080` en `project.godot` (por defecto 1280x720, x2).

```
Godot_v4.8-stable_win64.exe --path . --write-movie art/capturas/frames/f.png --fixed-fps 30 --quit-after 900 -- --demo-lateral
```

Motor: **Godot 4.8**.

## Pixel art

- Resolución de juego 640x360. El mundo se pinta en un `SubViewport` de 640x360 (filtro nearest, transformaciones
  y vértices ajustados al píxel) que se amplía x3 a 1920x1080; el HUD va fuera, a resolución completa.
- La lógica sigue en unidades de mundo de 1920x1080 (90 por unidad de juego, tile de 64); la cámara tiene zoom 1/4,
  así que **1 píxel de juego = 4 unidades**. Los sprites se guardan ampliados x4 (vecino más cercano) y caen exactos
  en la rejilla; el brazo de Halbert gira dentro del SubViewport, así que rota sobre píxeles de juego.
- Personajes en celdas de 64x64 (Halbert ~50 px de alto), tiles de 16x16, contorno oscuro, paleta del art bible
  del 2D (`old/wizrless_2d/design/art/art-bible.md`, `tools/comfyui/palette.py`).
- `tools/artgen/pixel/pixel_kit.py` genera el kit: el nativo va a `art/pixel/` (para revisar) y el x4 a `assets/`.
  `tools/artgen/pixel/pixelize.py` pixeliza renders de perfil de Blender (alternativa probada y descartada).
- Halbert sale del pipeline por piezas `tools/artgen/pixel/halbert_anims.py` (ver `tools/artgen/pixel/README.md`).

## Estructura

```
project.godot            Wizardless lateral (1920x1080 lógico, ventana 1280x720)
scenes/main.tscn         sala de prueba del Claustro
scenes/characters/       un personaje, una escena: halbert, devium, novicio, acolito, guardia, gato, estatua_cristal. Los
                         enemigos heredan de enemigo.tscn (Sprite, Cuerpo/Caja donde recibe golpes, PuntaVarita, IA...);
                         vida, velocidad y ataque siguen en data/enemies y data/bosses
scripts/main.gd          SubViewport pixel, sala por mapa de texto, cámara, armas, entrada, interfaz para el combate
scripts/halbert.gd       movimiento (CharacterBody2D propio), apuntado, cuerpo + brazo que gira
scripts/room.gd          TileMapLayer (piedra sólida, repisas one-way), consultas de suelo y paralaje
tools/godot/hojas_a_tres.gd  tras regenerar unas hojas (*_side.json + png): rehace el SpriteFrames <nombre>.tres de la
                         escena, respetando la velocidad y el bucle de cada animacion ajustados en el editor
scripts/demo_pilot.gd    piloto automático de la demo
scripts/hud.gd           HUD (del iso)
scripts/combat/          del iso sin cambios salvo Iso -> Side: AttackData, WeaponData, StatusData + StatusEffects,
                         ReactionData + Combat (reacciones, Alma, grimorio, registro), EnemyData, EnemyAttackData,
                         Vfx, AshDissolve. Rehechos para lateral: Side (escala), Projectile, FrostPillar, Enemy (maniquí)
data/                    armas, ataques, estados, reacciones y enemigos (del iso)
shaders/entity.gdshader  destello, tinte de estado y disolución en cenizas
assets/
  characters/halbert/    Halbert: 32 animaciones del pipeline por piezas (tools/artgen/pixel/README.md), halbert.tres,
                         halbert_soul.tres (ojos y grietas del alma; aura en shaders/soul_aura.gdshader), brazo con báculo en 13 ángulos, halbert_side.json
  characters/halbert_px/ primera versión pixel (ya no se usa)
  characters/novice_px/  novicio: Halbert con sayal pardo y ojos ámbar
  environment/claustro_px/ tiles 16 px, fondos de paralaje, pilar de cristal, side_kit.json
  vfx/crystal/, ui/icons/  efectos e iconos (del iso)
art/      (ignorado por Godot) capturas, pixel/ (kit nativo), lateral_pintado/ (primer intento, pintado), fuentes
tools/    (ignorado por Godot) pipeline de arte: artgen/pixel, artgen/blender (render_side, side_kit), comfyui
old/      (ignorado por Godot) wizardless_iso y wizrless_2d
```
