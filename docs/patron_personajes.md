# Patrón de personajes encapuchados

Medido sobre el primer fotograma de `art/pixel/halbert/halbert_idle.png` (80x72 px de juego, pies en la fila 71).
El brazo de Halbert es una pieza aparte y no entra en las medidas. Datos en
`art/pixel/plantilla/humanoide_encapuchado.json`; maniquí en `art/pixel/plantilla/humanoide_encapuchado.png`
(guías) y `humanoide_encapuchado_mascara.png` (silueta). Verificador: `tools/artgen/pixel/check_proportions.py`.

## Halbert, cifras

| medida | valor |
|---|---|
| alto total | 51 px (pies en la última fila del lienzo) |
| capucha (cima → borde sobre los hombros) | 16 px = 31 % del alto, 3,19 cabezas |
| ancho de la capucha | 22 px (43 % del alto) |
| abertura de la cara | filas 7-15 de la capucha, 5-6 px, pegada al borde delantero |
| cuello/hombros (filas 16-20) | 24 px |
| pecho (21-27) | 22 px |
| cintura (28-33) | 24,5 px |
| bajo de la túnica (34-44) | 31 px (cuenta la capa rota, que se abre hacia atrás) |
| pies (45-50) | 34 px |
| ancho / alto | 0,67 |
| inclinación | el borde delantero baja casi recto (x 48-52); el trasero se abre 12 px de los hombros a los pies |

Las anchuras se miden sobre la masa: el verificador quita lo que mide 1 px de grueso (varitas, mechones) con una
apertura de 2x2 y se queda con la componente mayor.

## Estilo (Halbert y Devium coinciden; es del dibujante, no del personaje)

- Contorno exterior de 1 px en (22,3,19), un ciruela casi negro, nunca negro puro. El 89-94 % del borde es oscuro.
- Contorno interior: el mismo color separa las piezas grandes (capucha/bufanda, capa/cuerpo, mano). Los pliegues
  usan el tono más oscuro de la tela, no el contorno.
- 4 tonos por tela. En Halbert: (41,20,65) pliegue, (60,36,104) sombra, (88,54,150) base, (117,77,191) luz.
  Unos 24 colores por figura; Devium llega a 50 por los adornos.
- Luz desde delante y arriba: el lado de la cara (derecha) lleva la luz y la nuca y la espalda, la sombra.
- Grupos de 2 px o más. Un 12-13 % de los píxeles no tiene vecino del mismo color: son las líneas de pliegue y los
  brillos de 1 px, no ruido.
- Pliegues: líneas diagonales de 1 px en el tono de pliegue, con la luz al lado.
- Manos de 2x2 a 3x3 px. Botas: 2 filas oscuras bajo el bajo.
- Sin alfa parcial.

Contraste con otros fotogramas: corriendo, Halbert ocupa 53 px por el bote y en el lanzamiento 51. Los anchos de
hombros y pecho se mantienen a ±1,5 px; los del bajo y los pies cambian con la capa (de 26 a 34). Devium comparte
el estilo pero no la masa: 2 cabezas y 35-46 px de ancho.

## Referencias de Alberto frente a Halbert

| | Halbert | referencia 1 | referencia 2 |
|---|---|---|---|
| capucha / alto | 31 % | 44 % | 48 % |
| ancho de capucha / alto | 43 % | 45 % | 36-40 % |
| cuerpo (con mangas o brazos) / alto | 47 % (hombros) | 52 % | 47 % |
| bajo de la túnica / alto | 61 % (con capa) | — | 43 % |
| cabezas de alto | 3,2 | ~2,3 | ~2,1 |

Coinciden en el ancho de la capucha y en el ancho del cuerpo a la altura de los hombros (47 %). Chocan en el alto
de la capucha (31 % frente a 44-48 %) y en el bajo (Halbert lleva capa).

## Decisión para los novicios

- **Manda Halbert** en el alto total (51 px), en el tamaño de píxel (1:1, sin escalar), en el contorno
  (1 px, 22,3,19) y en el ancho de hombros y pecho (24 y 22 px). Así los novicios están en la misma escala
  y parecen del mismo dibujante.
- **Mandan las referencias** en el volumen de la capucha (unos 25 px, 49 %: ~2 cabezas), en el diseño
  (sin rostro, dos ojos claros, medallón, granate sobre gris azulado, cristal turquesa) y en la masa compacta del
  bajo, que no lleva la capa de Halbert.
- Ojos blancos (232,244,240), no los rojos o azules del alma de Halbert. Cristal en la rampa de la Sal:
  (52,140,170), (120,214,236), (214,248,252).

Objetivos y tolerancias en `art/pixel/plantilla/novicio_encapuchado.json` (`check_proportions.py --novicio`):
alto 51 (exacto), capucha 25 ±3, hombros 25 ±2, pecho 22 ±3, cintura 23 ±3, bajo 25 ±4, pies 22 ±4.
Las tolerancias son más anchas que el ±1 px pedido al principio: con la capucha chibi, las filas fijas de pecho y
cintura caen bajo el borde de la capucha, que varía por diseño.

## Qué fallaba en las seis primeras variantes (verificador contra Halbert)

| variante | capucha/cabeza | hombros | pecho | cintura | bajo | pies |
|---|---|---|---|---|---|---|
| 1 asustado | +1 | 0 | −2 | −6 | −17 | −21 |
| 2 decidida | −5 | −6 | −7 | −7 | −12 | −19 |
| 3 estudioso | −4 | −4 | −6 | −8,5 | −13 | −17 |
| 4 robusto | −5 | +2 | +4 | +2,5 | −8 | −11 |
| 5 pequeño | −1 | −9 | −7 | −11,5 | −20 | −21 |
| 6 rubia | −5 | −7 | −8 | −10,5 | −17 | −18 |

Cabezas de 11-12 px (4,3-4,6 cabezas de alto, frente a 3,2) y cuerpos de 6 a 21 px más estrechos: figuras de
proporción realista, delgadas, junto a un Halbert ancho y cabezón. El novicio dibujado a mano antes (`novicio`)
fallaba igual: 46 px de alto (−5) y entre 5 y 19 px más estrecho.

## Uso

```
python tools/artgen/pixel/check_proportions.py patron                 # vuelve a medir a Halbert y rehace la plantilla
python tools/artgen/pixel/check_proportions.py sprite.png --cell 64x64  # contra Halbert, ±1 px
python tools/artgen/pixel/check_proportions.py --novicio sprite.png     # contra el patrón del novicio
python tools/artgen/pixel/novice_hooded_gen.py --seeds 4                # bases Flux (apoyo)
python tools/artgen/pixel/novice_hooded.py                              # variantes A-D y hoja comparativa
```

El alto de la capucha se mide por el hueco negro de la cara (su fondo + 3 px) si lo hay. Si no, se busca dónde
la silueta se ensancha 3 px (los hombros). En los fotogramas de Halbert con el cuerpo inclinado esa segunda regla
da entre 11 y 19 px; la cifra fiable es la del reposo.
