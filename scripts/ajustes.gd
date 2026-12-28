class_name Ajustes
## Ajustes de presentacion compartidos por el HUD y los personajes.

## rotulos de nombre de los personajes (sobre ellos y el titulo al entrar en la arena).
## Los nombres siguen en los datos (display_name); esto solo decide si se pintan.
const mostrar_nombres := false

## nombre del jefe sobre su barra de vida (scripts/hud.gd)
const nombre_jefe := true

## DEPURACION: Halbert empieza (y reaparece) en la escalinata del patio trasero, a un paso del combate con Devium
## ("inicio_en_arena" del json), sin emboscada en el gran salon. false = el nivel normal, desde el inicio. Tambien se
## activa sin tocar esto arrancando con "-- --arena" (Godot --path . -- --arena)
const inicio_en_arena := false

## REPASO de las salas (scripts/repaso.gd): Halbert empieza siempre en la celda N1 sin leer ni escribir la partida
## guardada; N / B sala siguiente / anterior, J quita y pone a los enemigos (empiezan quitados), K captura en
## docs/captures/repaso/; nombre de la sala en una esquina; Halbert no muere. false = el juego normal
const repaso := true
## el nivel sale de las escenas (scenes/nivel_escuela.tscn y scenes/salas/escuela/): las salas que esten alli mandan sobre
## el json en lo suyo. false = solo data/levels/escuela_fase1.json, como antes (tambien con NIVEL=json)
const nivel_escenas := true

## chimeneas de la escuela en lugar de los hornos provisionales (tools/artgen/pixel/chimeneas.py): "C1" gotica de
## piedra, "C2" senorial con el escudo de la Escuela, "C3" de cocina con caldero; "" = el horno antiguo
const chimenea := "C3"

## piezas de la escuela redibujadas (tools/artgen/pixel/piezas_castillo.py): sale el dibujo nuevo (<pieza>_v2*.png)
## de cada pieza que lo tenga; las que se pongan aqui vuelven al antiguo, p. ej. ["tonel", "seto"].
## PIEZAS_ANTIGUAS=1 en el entorno las vuelve todas al antiguo, para comparar
const piezas_antiguas: Array[String] = []

## fondos frontales de prueba (tools/artgen/fondo_frontal.py): pared del fondo de frente, sin fuga ni suelo pintado.
## Por sala: "v1" imagen de FLUX sobre maqueta plana, "v2" sillares del juego con elementos, "v3" v2 con arcos y otra
## sala detras con parallax. Sin la sala aqui, su fondo de antes. FONDO_FRONTAL=v1|v2|v3|- en el entorno los cambia
## todos a la vez ("-" = los de antes), para comparar. S1: "p1" hornacinas, "p2" arqueria, "p3" FLUX en alzado
## (tools/artgen/fondo_bodega.py)
const fondo_frontal := {"K1 Comedor de servicio": "p1", "G3-G4 Gran salón": "p1", "S1 Bodega": "p1",
		"N1 Celda": "p1", "N6 Sala de estudio": "p1", "A1 Primeras letras": "p1", "K2 Cocina grande": "p1",
		"A2-A3 Aula magna": "p1", "A4 Aula de runas": "p1", "A5 Sala de prácticas": "p1", "A6 Galería de maestros": "p1",
		"K3 Hornos": "p1", "K4 Despensa": "p1", "N5 Lavatorio": "p1", "S2 Túnel de carros": "p1",
		"N2 Corredor de celdas": "p1", "N3 Galería de los ventanales": "p1", "N4 Dormitorio común": "p1",
		"G1 Galería alta": "p1", "G2 Antesala": "p1",
		"T1 Huerto": "p1", "T2 Claustro": "p1"}

## ornamentos (muebles y piezas) en la gama de los fondos P1, con sombra de contacto, en las salas que lo tienen
const ornamentos_p1 := true
## velas con llama de particulas (scenes/fx/llama.tscn) y solo la parte solida en sprite; false = las de antes
const velas_particulas := true
## luz general de los interiores: lo que se ve donde no llega ninguna vela (antes 0.86, 0.82, 0.78). El patio, el
## huerto y el claustro conservan la suya (Level.ambiente)
const luz_ambiente := Color(0.36, 0.34, 0.38)
## fuerza de las velas en los interiores (1 = la de antes)
const luz_velas := 2.2
## luz local muy tenue alrededor de Halbert (nodo LuzLocal de su escena) para separarle del fondo: prueba, apagada
const luz_halbert := true    # provisional, de prueba

## camara con Phantom Camera (scripts/camara.gd, valores en data/camara/camara.tres); false = la camara antigua
const camara_fantasma := true

## el novicio de la hoja de Alberto (novice_sprites.png) como enemigo aparte, el acolito (false), o en lugar del
## novicio actual en todo el nivel (true)
const acolito_sustituye_novicio := false

## textos del HUD, uno por uno (todos apagados: solo barras, iconos de hechizos con su enfriamiento e iconos de
## estado). Siguen siempre: los dialogos de Devium, la decision (dos opciones con su tecla), los numeros de dano y,
## en el cierre del nivel, como seguir.
const texto_barras := false          # "Vida 80 / 100", "Magia 60 / 100"
const texto_sala := false            # nombre del nivel y de la sala
const texto_armas := false           # nombre del arma y modo ("1 arma · potencia 100 %")
const texto_teclas_hechizos := false # tecla sobre cada icono de hechizo
const texto_ayuda := false           # ayuda de teclas (abajo a la izquierda)
const texto_estados := false         # estados de Halbert ("Cristalizado ×2")
const texto_avisos_jefe := false     # "Intro: saltar"
const texto_rotulos := false         # rotulos emergentes: oleadas, altar, frasco, fase de Devium, grieta, Sal...
const texto_reacciones := false      # nombre de la reaccion alquimica al provocarla
const texto_avisos_combate := false  # "bloqueado", "¡aturdido!"
const texto_muerte := false          # "Halbert ha caído" (la reaparicion es automatica)
const texto_resumen := false         # resumen del cierre del nivel (decision, alma, lo conseguido)
const texto_depuracion := false      # avisos de depuracion ("aún no en lateral")

## dialogos: retratos en alta resolucion (assets/ui/retratos_hd/, fuera del pixel art, asomando sobre el cuadro);
## false = los bustos de pixel art de 72x72 dentro del cuadro (assets/ui/retratos/)
const retratos_hd := true

## dialogos: nombre de quien habla sobre el cuadro (Alberto no quiere nombres en pantalla)
const dialogo_nombres := false

## magia: valores antiguos para comparar (data/player/magia_antigua.tres: Dardo 4 de coste y 0,4 s, Descarga 22 y
## 3 s, recarga 18/s tras 0,45 s, sin agotado). false = los de ahora (data/player/magia.tres y data/attacks/)
const magia_antigua := false

## fuente del Patio de la Fuente. Rococo, solo decorado y sin colision (el patio queda llano; Devium se sienta en el
## borde en la intro): "R1" taza en concha y jarron, "R2" cartela de volutas, "R3" gran venera
## (tools/artgen/pixel/fuente_rococo.py). Heladas, con el pilon solido de 8 x 2 casillas: "F1" tres tazas,
## "F2" hechicero fundador, "F3" aguja gotica (tools/artgen/pixel/fuente.py); "" = la fuente antigua
const fuente_variante := "R1"

## pisables del Patio de la Fuente (en lugar de las repisas de madera): repisas de un sentido con el dibujo detras.
## "B1" banco de piedra (se pisan el asiento y el respaldo). Mas altas y anchas: "P1" tribuna sobre columnas, "P2" arqueria del claustro, "P3" pedestal con mensulas
## (tools/artgen/pixel/patio_plataformas.py); "" = las repisas de madera de antes
const patio_plataformas := "B1"

## columnas de primer plano que pasan por delante de los personajes en las salas grandes de la escuela
## (scripts/escuela_fondos.gd); false = sin ellas
const primer_plano := true

## altares (scripts/level_altars.gd). Los normales pueden romperse al encenderlos con el alma en altar_alma_riesgo
## o menos: probabilidad altar_rotura_min ahi y altar_rotura_max con el alma a -100, en linea recta entre medias
const altar_alma_riesgo := -10.0
const altar_rotura_min := 0.10
const altar_rotura_max := 0.60

## guardar la partida en disco (user://partida.json) al usar un altar y seguir desde ahi al abrir el juego. Con el
## inicio de depuracion junto a la arena (inicio_en_arena) no se guarda ni se carga
const guardar_partida := true
