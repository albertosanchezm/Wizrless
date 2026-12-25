# Diálogos

Wizardless usa **Dialogue Manager 4.3.0** (Nathan Hoad, MIT), en `addons/dialogue_manager`. El cuadro que se ve en
el juego es nuestro: `scenes/ui/dialogo.tscn` (`scripts/ui/dialogo.gd`).

## Abrir y escribir un diálogo

Los diálogos están en `data/dialogos/*.dialogue`. En el editor de Godot, ábrelos con doble clic o desde la
pestaña **Dialogue** de arriba. Son texto:

```
~ intro
Devium: Me dijeron que no te mirara a los ojos.
Devium: Llevo diez años durmiendo a tres pasos de ti, Halbert.
=> END
```

- `~ nombre` empieza un título: el punto desde el que se lanza el diálogo.
- `Quien: frase` es una línea. El nombre no sale en pantalla mientras `dialogo_nombres` siga en false en
  `scripts/ajustes.gd`.
- `=> END` termina el diálogo; `=> otro_titulo` salta a otro título.
- En el juego, las frases se escriben letra a letra:
  - **Intro**, **Espacio**, clic o **A** del mando completa la frase y pasa a la siguiente;
  - **Esc** o **B** salta el diálogo entero;
  - mientras dura, Halbert no se mueve ni lanza y los enemigos no atacan.

## Opciones

```
~ decision
Devium: ...
- Perdonar [#mantener]
	set alma += 15
	set eleccion = "spare"
- Rematar [#mantener]
	set alma -= 15
	set eleccion = "kill"
=> END
```

- Cada `- texto` es una opción. Se elige con flechas, W/S, la cruceta o el ratón, y se confirma con Intro, Espacio,
  clic o A.
- `[#mantener]` obliga a mantener la tecla 1 s, para que no se elija por accidente. Al abrirse el cuadro, la
  tecla o el clic que venía del combate no cuenta.
- Lo que va sangrado debajo de una opción solo ocurre si se elige.

## Condiciones y cambios

El diálogo puede leer y cambiar:

| Qué | Para qué |
|---|---|
| `alma` | Valor del alma, de -100 a 100. |
| `tiene("sal")` | Si Halbert tiene esa arma: novicio, sal, aurum o azufre. |
| `hablado("intro")` | Si ese título ya se ha visto entero. |
| `eleccion` | Lo que se ha elegido. Lo lee quien lanzó el diálogo. |

Ejemplos:

```
if alma > 20
	Devium: Aún te queda algo de luz.
elif tiene("sal")
	Devium: Te llevas mi frío.
else
	Devium: ...
- Preguntar por la fuente [if not hablado("fuente")] => fuente
set alma += 5
```

## Colocarlo en el nivel desde los datos

En `data/levels/<nivel>.json`, añade una lista `dialogos`:

```json
"dialogos": [
  {"archivo": "devium", "titulo": "intro", "zona": [200, 30, 4, 6], "una_vez": true}
]
```

| Campo | Qué es |
|---|---|
| `archivo` | Nombre del archivo en `data/dialogos/`, sin `.dialogue`. |
| `titulo` | El título `~` desde el que empieza. |
| `zona` | Rectángulo en casillas: x, y, ancho y alto, como las `salas`. El diálogo se abre cuando Halbert entra. |
| `una_vez` | Si es true, sale una sola vez. Si es false, sale cada vez que Halbert vuelve a entrar. |

Las frases cortas en pleno combate salen como bocadillo y no paran el juego. Desde código se lanzan así:
`Vfx.speech_bubble(..., await Dialogo.line_text(recurso, "titulo"), ...)`, como hace Devium en
`scripts/boss/devium_fight.gd`.

## Devium

Sus frases están en `data/dialogos/devium.dialogue`:

- `intro`: en el cuadro, solo la primera vez que entras al patio;
- `levantarse` y `fase_2`: bocadillos;
- `decision`: perdonar o rematar;
- `perdonado` y `rematado`: los finales.

Los pilotos automáticos pasan por el mismo cuadro que un jugador: avanzan las frases solos y eligen la opción con
su `decide_key()`. Los textos antiguos de `data/bosses/devium.tres` ya no se usan.

## El cuadro y los retratos

- El cuadro está siempre abajo, en el pergamino, también en la decisión. Si tapa a alguien, la cámara se recoloca
  al abrirse (un solo movimiento) y no se mueve mientras se habla; si los dos ya se ven encima, no se mueve.
- **Solo se ve el retrato de quien habla.** Regla para todos los personajes, también los que vengan:
  - Halbert siempre a la izquierda, mirando a la derecha.
  - Su interlocutor (Devium aquí, cualquier otro después) siempre a la derecha, mirando a la izquierda.
  - El que calla no aparece, ni apagado. Una línea sin nombre (narración) no lleva retrato.
  - En las opciones (la decisión), habla Halbert: su retrato a la izquierda. La línea previa de Devium ("...")
    lleva el de Devium.
  - Al cambiar de hablante, el que sale se funde en 0,1 s y el que entra aparece en 0,14 s.
  - El cuadro no se mueve ni cambia de tamaño: el texto ocupa el hueco del lado sin retrato.
- El retrato sale del nombre de la línea y de la etiqueta `[#retrato=...]`:

```
Devium: Me dijeron que no te mirara a los ojos.          → devium_normal.png
Devium: ... [#retrato=vencido]                           → devium_vencido.png
```

  Se busca `assets/ui/retratos/<quien>_<retrato>.png` (en minúsculas); si no existe, `<quien>_normal.png`. Sin
  etiqueta, `normal`. Si solo habla uno, el otro hueco lo ocupa el que se pasa a `Dialogo.start(..., partner)`.
- Los ojos de Halbert van en `halbert_ojos.png`, en blanco: el juego los tiñe del color de su alma.
- Con `Ajustes.retratos_hd` (el valor actual) se usan los retratos pintados de `assets/ui/retratos_hd/`, mismos
  nombres. Los genera `tools/artgen/retratos_hd.py game` desde los elegidos de `art/retratos_hd/` (Halbert
  `elegidos/halbert_tmp_00015.png`, Devium `elegidos/devium_tmp_00019.png`); `devium_vencido` se deriva del
  normal (más oscuro, ojos apagados, algo hundido).
- Los originales editables están en `art/pixel/retratos/` (72x72, a píxel nativo). Se pueden retocar a mano:
  `tools/artgen/pixel/retratos.py` solo los crea si faltan (con `--rehacer` los rehace) y siempre los copia a
  `assets/ui/retratos/`. Hay retratos de `halbert_normal`, `devium_normal` (sereno) y `devium_vencido`.
