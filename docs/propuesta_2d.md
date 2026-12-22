# Replanteo en 2D — propuesta

*2026-12-22. Maquetas en `art/capturas/mockup_2d/` (misma escena del refectorio con tres cámaras, generadas con
`tools/artgen/blender/mockup_2d.py`).*

## Punto de partida

La vista isométrica 2:1 (rombos, todo en diagonal) no convence. Lo que ya funciona y no depende de la cámara:

- Alquimia: armas, ataques, estados y reacciones como datos (`data/`), Alma, grimorio, registro de combate.
- Enemigos como datos (EnemyData / EnemyAttackData), IA común (percepción, estados, separación), avisos.
- Vida de Halbert, HUD, oleadas (Encounter), piloto de demo.
- Pipeline de arte: personajes rigged en Blender renderizados a sprites con luz y sombra horneada; kits de
  claustro y refectorio. Cambiar de vista = cambiar la cámara del render, no rehacer modelos.

Lo que sí depende de la cámara: la proyección (`Iso`), el suelo en rombos, los muros cortados en tiras para el
Y-sort, y el número de direcciones de los sprites.

## Opciones

### A. Lateral (acción / metroidvania) — `mockup_lateral.png`

Cámara casi horizontal. Halbert corre, salta y lanza hacia los lados. Es el concepto original de Wizrless
(Hollow Knight, Blasphemous).

- **A favor:** la identidad más fuerte y legible; muros, arcos y columnas lucen de frente; solo 2 direcciones
  de sprite (se renderiza mucho más detalle por personaje); encaja con exploración y jefes.
- **En contra:** el combate actual está pensado desde arriba. Hay que rehacer movimiento (gravedad, salto,
  plataformas), puntería, avisos (en el suelo dejan de verse: pasan a ser columnas, arcos o líneas en el aire),
  muro de escarcha, minas, el escudo frontal del centinela y la IA (patrullas sobre plataformas). Los combates
  de 6 enemigos a la vez son más difíciles de leer en lateral.
- **Se reaprovecha:** datos de alquimia, estados, reacciones, vida, HUD, registro, enemigos como datos (con
  ataques reajustados) y el arte 3D. El proyecto 2D archivado tiene movimiento y salas laterales (Godot 4.6).

### B. Lateral con profundidad (tipo beat'em up) — `mockup_cinturon.png`

Cámara lateral algo elevada (~22°). Se ve el muro de frente como en A, pero el suelo es una franja por la que
se anda en x y en profundidad, sin salto.

- **A favor:** aspecto lateral de A sin perder el combate actual (avisos en el suelo, rodear al centinela,
  distancia, muro de escarcha). Las salas se leen como escenarios.
- **En contra:** la franja de suelo es estrecha: los combates se aplanan en horizontal y hay menos sitio para
  esquivar; la profundidad engaña a veces (¿está delante o detrás?).
- **Cambio técnico:** proyección (x, y·0,37), suelo y muros como fondos laterales, sprites en 4–6 direcciones.

### C. Cenital 3/4 (vista superior recta) — `mockup_cenital.png`

Cámara alineada con los muros a ~50°, sin diagonales: la sala se ve como una planta, con el muro del fondo en
alto (Hades, Children of Morta, Zelda moderno en 2D).

- **A favor:** es el mismo juego que hay ahora, más claro: el suelo es una rejilla recta, el espacio se lee mejor
  que en isométrica y los avisos se ven enteros. Cambio técnico mínimo: la proyección pasa a (x, y·0,77), el
  suelo y los muros se renderizan con la nueva cámara y los sprites se re-renderizan a 50° (mismo pipeline).
  M1–M3 siguen valiendo tal cual.
- **En contra:** sigue siendo "desde arriba": si lo que no convence es eso, no lo resuelve. Los muros laterales
  se ven de canto y hay que decorarlos aparte.

## Recomendación

Depende de qué no convence:

- Si es **el aspecto** (rombos, diagonales, muros que parecen falsos): **C**. Mantiene todo el combate de M3 y
  el cambio cabe en un hito corto (proyección, suelo, muros y re-render de los 5 personajes).
- Si es **el tipo de juego** (prefieres acción lateral, como el Wizrless original): **A**, asumiendo que el
  combate de alquimia se rediseña para el plano lateral (es un MVP nuevo, no un ajuste).
- **B** es el término medio: se puede probar sin perder el combate actual.

## Siguiente paso según la elección

1. **C:** cambiar `Iso` por la proyección cenital, renderizar suelo, muros y columnas con la nueva cámara,
   re-renderizar los personajes a 50°, y repetir la demo del refectorio para comparar con el clip isométrico.
2. **A:** escribir el concepto del combate lateral (qué es cada arma y cada aviso en lateral), recuperar el
   movimiento del proyecto archivado y montar una sala de prueba con Halbert, un novicio y un centinela.
3. **B:** como C pero con la cámara a 22° y salas alargadas.
