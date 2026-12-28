# Nivel «Descenso a la Fuente»

> **Nivel retirado el 2026-12-25.** Lo sustituye la escuela (`docs/nivel_escuela.md`). Su escena y sus datos están en el
> historial de git (commit 91ab400). Este documento se conserva por las medidas del salto, los novicios y Devium.

*2026-12-23. Primer nivel jugable del lateral: de la celda de Halbert a la arena de Devium, en el patio de la
Fuente. Datos en `data/levels/descenso_fuente.json`; vista general en `docs/captures/nivel_vista_general.png`.*

## Cómo se arranca

- Jugar: `jugar.bat` (escena principal `scenes/nivel.tscn`).
- Sala de pruebas de antes: `-- --sala-prueba`. Las demos `--demo-lateral`, `--pose-check` y `--aura-check` la
  siguen usando.
- Piloto del nivel: `-- --demo-nivel`. Recorre el nivel de la celda a la arena y vuelve a la capilla. Si se le
  pasa `SHOT_DIR=<carpeta>`, saca una captura por sala.
- Vista general:
  1. `SHOT_DIR=<carpeta> … -- --nivel-mapa`
  2. `python tools/artgen/pixel/level_overview.py <carpeta> data/levels/descenso_fuente.json <salida.png>`

## Recorrido

| Sala | Qué pasa |
|------|----------|
| 1 Celda | Inicio y reaparición mientras no se active el altar. Catre, mesa y velas. |
| 2 Corredor | Tres novicios: dos en el suelo y uno sobre la repisa. Bloque que hay que saltar. Puertas de celda. |
| 3 Escalera rota | Bajada por repisas a 3 tiles de distancia, que también se pueden subir. Dos novicios. Alcoba secreta. |
| 4 Refectorio | Al entrar (x > 143) se cierran los rastrillos 140 y 200. Hay dos oleadas (3 y 4 novicios); al acabarlas se abren. |
| 5 Capilla | El altar cura y fija la reaparición. La puerta sellada es decorado, con un sello y una luz azul tenue. |
| 6 Patio de la Fuente | Arena del jefe. Al pasar x = 248 se cierra el rastrillo 238 y sale el título «Devium». Sin combate, se reabre a los 3 s. |

**Alcoba secreta.** Tiene la curación de un solo uso. No se alcanza con el salto normal: desde el borde de la
repisa 26, los pies suben solo hasta y = 22,55. Sí se alcanza poniendo el Muro de escarcha sobre esa repisa y
subiéndose a él: los pies llegan a y = 19,74. Ambas cosas las comprueba el piloto.

**Muerte.** Al morir se reaparece en el altar (o en el inicio) con la vida llena. Las oleadas que no se hayan
completado vuelven a empezar y las puertas se abren.

## Salto real de Halbert (medido por el piloto)

- **Alto:** 3,44 tiles. Las repisas están a 3 tiles, así que se suben con margen.
- **Hueco corriendo:** 5,39 tiles de despegue a aterrizaje al mismo nivel. El plano suponía 4.

## Cambios respecto al plano

- **Repisa `[125, 26, 133]` → `[125, 26, 135]`.** Con el pilar sobre la punta original, Halbert se quedaba a
  menos de medio tile del suelo de la alcoba (necesita 5 tiles en horizontal y el salto desde el pilar da unos 3).
  Alargada dos tiles, el pilar queda a 2,5 tiles de la boca. El salto normal desde esa repisa sigue sin llegar,
  porque la alcoba está 6 tiles más arriba.
- **Nuevo `cielo_abierto: [238, 0, 300, 18]`.** El patio queda abierto hasta arriba para que se vea el cielo
  nocturno con las torres del castillo recortadas.

## Novicios

Usan la IA de `scripts/combat/novice_ai.gd`:

- Patrullan su plataforma y no se caen de ella.
- Ven a Halbert si está a menos de 9 unidades, con línea de visión y con los dos dentro de la pantalla. Nunca
  atacan desde fuera de ella.
- Guardan distancia dentro de su plataforma.
- Lanzan la Chispa de Sal (7 de daño) con aviso: la mano brilla cada vez más y aparece una línea tenue hacia
  donde van a disparar, durante 0,7 s. Dejan de seguir a Halbert 0,15 s antes del disparo.

## Pendiente

- **Combate con Devium.** Implementado en `scripts/boss/devium_fight.gd` (valores en `data/bosses/devium.tres`).
  Ataques: lanzas en abanico, deslizamiento y estalagmitas (fase 1); suelo helado, estalagmitas y carga (fase 2).
  - Estalagmitas: la grieta se marca bajo Halbert, fija, y el grupo entero (3 en fase 1, 5 en fase 2, pegadas a
    1,125 tiles; en fase 2, a 1 tile y las de los extremos, las más bajas) brota 1 s después. Nunca sobre otras
    en pie. En pie dañan al tocarlas (6, lados y arriba); si brotan con Halbert dentro, le perdonan el contacto
    hasta que sale. Al acabar su tiempo explotan (aviso 0,6 s con la cúpula del radio, 1,5 tiles, 8 de daño, una
    vez por grupo); rotas a disparos o por la carga, no explotan. Junto a la pared del fondo no dejan un hueco
    estrecho.
  - Fase 2, dardos encadenados (2 de cada 3): tras marcar las estalagmitas, Devium lanza dos dardos al borde del
    grupo de su lado (y un poco más allá), para que lleguen cuando Halbert sale por ahí; el lado lejano queda libre.
  - Carga: el suelo que recorre queda sembrado de esquirlas de hielo 10 s (`charge_trail_time`; textura
    `tools/artgen/pixel/esquirlas_suelo.py`). Asoman con aviso (escarcha que cruje) y no dañan hasta pasado
    `charge_trail_warn` (0,8 s) o lo que se tarda en subir a la repisa más cercana desde esa casilla, +0,15 s
    (hasta ~2,5 s en el centro del patio). Luego dañan 6 al pisarlas (`charge_trail_damage`, repite con la
    invulnerabilidad) con un empujón pequeño hacia arriba; no resbalan. Se escapa subiendo a una repisa o
    rompiéndolas a disparos hacia el suelo: Dardo limpia 2 casillas, Descarga 5 (`charge_trail_clear*`); el
    hueco queda seguro hasta otra carga. Son bajas: no frenan disparos horizontales. Si Devium vuelve a cargar
    por encima, renueva el tiempo. El último segundo se agrietan y se deshacen, sin explotar. Con Halbert en
    una repisa Devium no elige estalagmitas, carga ni deslizamiento, y dobla el peso de las lanzas.
    Aturde solo al chocar con el borde del patio.
  - Suelo helado (fase 2): provisional, hiela medio patio (`ice_fraction` 0,5; 1,0 = todo), el lado de Halbert, o
    el otro si ese ya lo cubre un rastro reciente de la carga.
  - Los muros de cristal y las estatuas de cristal siguen en el código pero fuera de los pesos.
- **Pisables del patio.** Piedra en lugar de las repisas de madera (`Ajustes.patio_plataformas`;
  `tools/artgen/pixel/patio_plataformas.py`), en `repisas_patio` del json. Por defecto B1, un banco de 6 tiles: el
  respaldo, a 2,25 tiles del suelo, libra de la carga y de las esquirlas; el asiento, a 1, hace de escalón. Con "" vuelven las de madera.
- **Fuente del patio.** Rococó y solo decorado (`Ajustes.fuente_variante`, R1 por defecto;
  `tools/artgen/pixel/fuente_rococo.py`): sin colisión, el patio es llano. Devium se sienta en el borde en la
  intro y baja flotando al levantarse. Con F1-F3 o la antigua vuelve el pilón sólido (`solido_fuente` en el json).
- **Grieta del patio.** Está cerrada (roca con una veta de luz).
