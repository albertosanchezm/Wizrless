# Replanteamiento 2D: metroidvania lateral en pixel art

*2026-12-22. Decisión de Alberto: opción A de `docs/propuesta_2d.md` (lateral metroidvania) y, después,
pixel art moderno aprovechando los sprites del Wizrless 2D original.*

## Movimiento y controles

- Correr (A/D o stick izq.), saltar (Espacio / A) con altura variable, coyote time 0,1 s, buffer 0,1 s y
  plataformas permisivas. Bajar de una repisa: S + Espacio.
- Apuntar en cualquier ángulo con ratón o stick der.; Halbert mira hacia donde apunta. Se lanza andando (el
  cuerpo anda, el brazo con el báculo apunta) y en el aire (suspensión breve de 0,15 s al lanzar).
- Sin esquiva: Shift / B queda para el Paso.
- Clic izq./der. = básicos de arma 1/2, Q/E = potentes; con 1 arma, izq. básico y der. potente.
  1/2/3 equipan armas, Tab grimorio, W o F interactuar.

## Ataques en lateral

- Lanza de cristal y Rayo: en cualquier ángulo.
- Muro de escarcha: pilar de cristal que brota del suelo donde apuntas; para proyectiles, cristaliza y es
  plataforma 4 s.
- Lanza solar: atraviesa en línea. Llamarada: cono hacia donde apuntas; hacia abajo en el aire frena la caída.
- Mina de brasa: se lanza en arco, rebota una vez y se pega a suelo o pared.

## Enemigos

- Novicio: patrulla su plataforma sin saltar huecos. Acólito: busca plataformas altas. Familiar: vuela libre.
- Centinela: escudo frontal; saltarle por encima y golpear por detrás, o Calcinación.
- Avisos legibles de lado: línea, arco o brillo en el enemigo (no círculos en el suelo).

## Arte: pixel art moderno

- Resolución de juego 640x360 x3 (1920x1080), escala entera, filtro nearest, cámara ajustada al píxel.
- Personajes en celda 64x64 (Halbert ~50 px), tiles 16x16, contorno oscuro, paletas del art bible del 2D
  (`old/wizrless_2d/design/art/art-bible.md`, `tools/comfyui/palette.py`).
- Un solo lado (Godot voltea). El brazo con el báculo es una pieza aparte que gira al ángulo exacto.
- Fondos en 3-4 capas de paralaje.

### Inventario de `old/wizrless_2d/assets/sprites` (M1 lateral)

| Recurso | Qué es | Estado | ¿Se usa? |
|---|---|---|---|
| `player/player_idle_run_attack.png` (448x192, celdas 64) | Halbert: correr 7, ataque 6, quieto 5 fotogramas; vista 3/4 mirando a la derecha | Completo y pulido | **Sí**: base de Halbert. Quieto 5 y correr 5 de 7 (en los dos últimos el báculo va pegado al cuerpo y no se separa limpio). El ataque no: lo sustituye el brazo que apunta |
| `player/death_main.png` (6 x 64) | Muerte de Halbert | Completo | **Sí** |
| `player/attack.png` (100x54) | Dos poses de Halbert con el báculo (prueba) | Suelto, sin uso en el 2D | No |
| — | Saltar, caer y aterrizar | **No existían** (el 2D reutilizaba correr y quieto) | Generados a partir de "quieto" (estirar, recoger y abrir el bajo de la túnica, aplastar) |
| — | Brazo que apunta | No existía | Dibujado a mano en código (manga, mano, vara, nudo con cristal de Sal) |
| `bosses/boss_devium.png` (640x448, celdas 64) | Devium: correr 7, quieto 4, levitar 4, ataques 7/4, fase 2 + ataque 4 | Completo | Aún no (no hay jefe en M1). Encaja en estilo; ojo: su paleta es rojo oscuro con cuernos, más de Azufre que de hielo/Sal |
| `bosses/boss_devium_portrait.png` (500x500) | Retrato para diálogo | Completo | Aún no |
| `backgrounds/room2_arena_bg.png` (1241x768) | Sala de armas: arcos, lámparas, estandartes, balcones | Completo (pixel art hecho con IA, vista frontal con suelo en perspectiva) | **Sí**: su parte alta (sin suelo) es el fondo lejano, a píxel de juego 1:1 |
| `backgrounds/room1_bg.png` (1114x713) | Sala con ventana y arcos | Completo, igual que el anterior | Reserva para otra sala |
| `tilesets/temp_tileset.png` (64x32) | Dos tiles de prueba | Placeholder | No: tiles nuevos de 16 px |
| `hazzards/spike_ice.png`, `spike_root.png` | Pinchos de hielo y de raíz | Completos | Aún no (trampas) |
| `attacks/fireball_portrait.png` | Icono de bola de fuego naranja | Completo, fuera de paleta (el fuego del art bible es magenta) | No |
| `ui/ui_heart_icon.png`, `ui_magic_icon.png` | Iconos de UI | Sueltos | No: el HUD es el del iso |
| `ai/*` | Pruebas Flux / Solstice (Halbert, soldado, roca, esporas) | Experimentos, estilo distinto (contorno grueso, plano) | No |

### Qué se generó y con qué

- Comparativa (Halbert original junto a una muestra): (a) Halbert 3D de perfil pixelizado a la escala del original,
  cuantizado a su paleta y con contorno (`tools/artgen/pixel/pixelize.py`). Resultado: figura alta y fina, de
  proporciones realistas, que no casa con el Halbert achaparrado de capucha grande del 2D. (b) Flux + LoRA no se
  probó: el estilo del original cubre lo que faltaba y la GPU estaba ocupada por un juego (PBZ.exe).
- **Elegido**: el Halbert original como base y lo que falta derivado de sus propios píxeles
  (`tools/artgen/pixel/pixel_kit.py`): cuerpo sin báculo, salto/caída/aterrizaje/golpe por deformación, brazo
  dibujado en su paleta. Novicio = cambio de paleta de Halbert (sayal pardo gris, ojos ámbar).
- Tiles 16x16 (sillares, coronación con musgo, repisas de madera con escuadra) y pilar de cristal facetado,
  dibujados por código en la paleta del mundo / de Sal. Plano medio: la arquería de Blender reducida a píxel de
  juego y ajustada a la paleta.

## Código

- Reutilizado del iso tal cual (solo `Iso` -> `Side`): AttackData, WeaponData, StatusData, StatusEffects,
  ReactionData, Combat (reacciones, Alma, grimorio, registro), EnemyData, EnemyAttackData, Vfx, AshDissolve,
  shader de entidad, HUD y todos los datos.
- Rehecho: movimiento (CharacterBody2D propio; LimboAI y PhantomCamera del 2D no hacen falta para esto), cámara,
  sala por mapa de texto con repisas one-way, Projectile, FrostPillar (pilar-plataforma), Enemy (maniquí) y la
  vista pixel (SubViewport).

## Pendiente

- Pasar a lateral el resto de ataques (Rayo, Lanza solar, Llamarada, Mina de brasa).
- IA de plataformas: patrulla del novicio, acólito a plataformas altas, familiar volador, centinela con escudo.
- Novicio, acólito, familiar y centinela con sprites propios (de momento el novicio es Halbert recoloreado).
- Devium como jefe; pinchos como trampas.
