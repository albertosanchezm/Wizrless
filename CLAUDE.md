# Wizardless

ARPG isométrico 2:1 (Diablo-like). El Wizrless 2D anterior está archivado en `old/wizrless_2d/` (con su propio
CLAUDE.md, GDD y ADR); no se toca salvo que se pida.

## Technology Stack

- **Engine**: Godot 4.8 (el 2D archivado en old/ sigue en 4.6.2)
- **Language**: GDScript
- **Arte**: sprites prerenderizados desde 3D — ver `README.md` → Pipeline de arte (`tools/artgen`)

## Engine Version Reference

@docs/engine-reference/godot/VERSION.md

Esa referencia está fijada en 4.6: las novedades de 4.7 y 4.8 no están documentadas ahí; verificar APIs en la documentación oficial.

## Convenciones

- Escala común de sprites: 115 px por unidad del mundo; tile de suelo = rombo 256x128.
- Direcciones de sprite: n, ne, e, se, s, sw, w, nw (en pantalla); animaciones `<anim>_<dir>` en el `.tres`.
- Pivote en los pies: `AnimatedSprite2D.offset` = `godot_offset` del `*_sheets.json`.
- `art/`, `tools/` y `old/` llevan `.gdignore`: Godot no los importa.
