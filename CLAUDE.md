# Wizardless

Metroidvania lateral en pixel art moderno (correr, saltar, apuntar en cualquier ángulo). Proyectos archivados, cada
uno abrible aparte y que no se tocan salvo que se pida: `old/wizardless_iso/` (ARPG isométrico, origen del combate)
y `old/wizrless_2d/` (Wizrless 2D original, con su CLAUDE.md, GDD, ADR y art bible; origen de Halbert y la paleta).

## Technology Stack

- **Engine**: Godot 4.8 (old/wizrless_2d sigue en 4.6.2)
- **Language**: GDScript
- **Arte**: pixel art; kit en `tools/artgen/pixel/pixel_kit.py` (ver `README.md` → Pixel art)

## Engine Version Reference

@docs/engine-reference/godot/VERSION.md

Esa referencia está fijada en 4.6: las novedades de 4.7 y 4.8 no están documentadas ahí; verificar APIs en la documentación oficial.

## Convenciones

- Resolución de juego 640x360; el mundo se pinta en un SubViewport x3 con zoom 1/4: 1 píxel de juego = 4 unidades.
- Unidades de mundo: 90 por unidad de juego (`Side.PPU`), tile = 64 (16 px de juego).
- Sprites guardados x4 con vecino más cercano; personajes en celda 64x64 de juego, tiles 16x16, contorno oscuro,
  paleta de `tools/comfyui/palette.py` (art bible del 2D).
- Personajes de perfil mirando a la derecha (Godot voltea); anims en `<nombre>_side.json`; pivote en los pies:
  `offset` = `godot_offset`. El brazo de Halbert es una pieza aparte que gira al ángulo exacto.
- Cada personaje es una escena en `scenes/characters/` con sus nodos a la vista (los enemigos heredan de `enemigo.tscn`);
  nada de montar personajes por código. Animaciones en `assets/characters/<nombre>/<nombre>.tres`.
- `art/`, `tools/` y `old/` llevan `.gdignore`: Godot no los importa.
- Velas de la escuela: las coloca Alberto a mano en `scenes/velas_escuela.tscn` (guía `docs/editar_velas.md`); el
  juego lee solo esa escena. Es suya, como sus dibujos: no se sobrescribe ni se mueven sus velas; los generadores
  solo añaden salas nuevas y nunca tocan las marcadas «revisada por Alberto». `velas_sitios.py` solo avisa.
- Salas en escenas (`scenes/salas/<id>.tscn`, `scenes/nivel_escuela.tscn`; guía `docs/editar_salas.md`): son de
  Alberto, como las velas. Los generadores leen su volcado y nunca las escriben; el conversor solo crea salas nuevas.
