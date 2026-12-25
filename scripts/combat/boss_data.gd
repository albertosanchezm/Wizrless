class_name BossData
extends EnemyData
## Un jefe como datos (data/bosses/): el cuerpo es el de un EnemyData (vida, radio, resistencia a la
## inmovilizacion) y aqui van sus fases, ataques, avisos y textos, para ajustar el combate sin tocar codigo.
## Distancias en unidades (90 de mundo), tiempos en segundos.

@export_group("Fases")
## fraccion de vida a la que empieza la fase 2
@export var phase2_at := 0.6
@export var phase1_name := "Duda"
@export var phase2_name := "Convicción"
## pausa (invulnerable) del cambio de fase
@export var phase_shift_time := 1.8
## espera entre ataques: [minimo, maximo] por fase
@export var gap_phase1 := Vector2(1.0, 1.5)
@export var gap_phase2 := Vector2(0.8, 1.2)
## pesos de cada ataque por fase (lances, slide, walls, ice, stalag, charge; "statues" sigue disponible pero sin
## usar: las estatuas de cristal se cambiaron por las estalagmitas)
@export var weights_phase1 := {"lances": 3.4, "slide": 2.2, "stalag": 2.2}
@export var weights_phase2 := {"lances": 1.5, "slide": 1.0, "ice": 1.2, "stalag": 1.4, "charge": 2.0}
## veces seguidas que puede repetir el mismo ataque
@export var max_repeat := 2
@export_group("Lanzas en abanico")
## lanzas por lanzamiento en la primera fase y en la segunda
@export var lance_count := 3
@export var lance_count_phase2 := 3
@export var lance_spread_deg := 14.0
@export var lance_telegraph := 0.7
@export var lance_damage := 10.0
## los dardos de hielo (abanico y encadenados) se rompen con el ataque de Halbert
@export var lance_destructible := true
@export var lance_speed := 7.0
@export_group("Deslizamiento")
@export var slide_speed := 9.0
## distancia de recolocacion (tiles): [minima, maxima]
@export var slide_tiles := Vector2(6, 14)
@export_group("Muros de cristal")
@export var wall_count := 2
@export var wall_hp := 24.0
@export var wall_telegraph := 0.6
@export var wall_lifetime := 14.0
@export_group("Suelo helado")
@export var ice_telegraph := 1.0
## parte del patio que hiela (1 = todo): pegada al lado de Halbert, o al otro si ese ya lo cubre un rastro de la carga
@export var ice_fraction := 1.0
@export var ice_time := 6.0
## agarre sobre el hielo (multiplica aceleracion y frenada de Halbert en el suelo)
@export var ice_grip := 0.12
@export var ice_cooldown := 12.0
@export_group("Estatuas de cristal")
@export var statue_count := 3
@export var statue_hp := 14.0
@export var statue_fire_every := 3.4
@export var statue_telegraph := 0.6
@export var statue_bolt_speed := 3.0
@export var statue_damage := 7.0
@export_group("Estalagmitas")
## Devium clava el baculo y el suelo se agrieta bajo Halbert: el grupo se marca centrado donde esta en ese momento
## (fijo, no le persigue) y brota entero a la vez stalag_warn s despues. Dana solo al salir; en pie son obstaculo
## bajo (paran dardos de los dos, se saltan) y se deshacen solas.
@export var stalag_count_phase1 := 3
@export var stalag_count_phase2 := 5
## separacion entre estalagmitas (tiles): pegadas, sin hueco seguro entre ellas. Medido con la velocidad real de
## Halbert: sobre hielo (agarre 0,12) recorre ~250 px en 1 s desde parado, y salir del grupo de 5 desde el centro
## pide 2 x 72 + 43 = 187 px; en suelo normal, ~440 px
@export var stalag_spacing := 1.125
## aviso (grieta) hasta que brotan
@export var stalag_warn := 1.0
@export var stalag_damage := 9.0
## vida: se rompen con uno o dos impactos de Halbert
@export var stalag_hp := 15.0
## segundos en pie antes de resquebrajarse
@export var stalag_life := 3.2
## como mucho a la vez en el patio
@export var stalag_max := 10
## separacion en fase 2 (grupo de 5): mas juntas, para que el grupo en pie se pueda saltar entero
@export var stalag_spacing_phase2 := 1.0
## en pie dana al tocarla (lados y arriba; zona algo menor que el dibujo: contact_scale de su media anchura)
@export var stalag_contact_damage := 6.0
@export var stalag_contact_scale := 0.75
## al acabar su tiempo explota: aviso (vibra, se agrieta, brilla y marca el radio) y estallido corto
@export var stalag_blast_warn := 0.6
@export var stalag_blast_radius := 1.5
@export var stalag_blast_damage := 8.0
## fase 2: tras marcar las estalagmitas, dardos hacia donde Halbert sale del grupo (probabilidad por lanzamiento)
@export var stalag_chain_chance := 0.67
## momento en que deben llegar los dardos encadenados al borde del grupo (s desde que se marca)
@export var stalag_chain_arrive := 1.1
## (sin usar desde que se marcan bajo Halbert: hilera desde Devium)
@export var stalag_both_sides_phase2 := true
@export var stalag_first := 1.8
@export var stalag_step := 0.2
@export_group("Rastro de esquirlas de la carga")
## el suelo que recorre la carga queda sembrado de esquirlas de hielo durante este tiempo
@export var charge_trail_time := 10.0
## dano al pisarlas (repite segun la invulnerabilidad de Halbert)
@export var charge_trail_damage := 6.0
## aviso minimo antes de que danen (asoman y crujen); donde la repisa queda lejos, mas (lo que se tarda en subir)
@export var charge_trail_warn := 0.8
## casillas que limpia un disparo: Dardo y Descarga (pierces_projectiles)
@export var charge_trail_clear := 2
@export var charge_trail_clear_pierce := 5
@export_group("Carga")
@export var charge_telegraph := 0.9
@export var charge_speed := 15.0
@export var charge_damage := 18.0
## alto del bloque de cristal (unidades sobre el suelo): por encima se esquiva saltando
@export var charge_height := 1.15
@export var stun_time := 1.5
## dano recibido mientras esta aturdido (multiplicador)
@export var stun_damage_mult := 1.5
@export_group("Textos")
@export var intro_lines: PackedStringArray
@export var rise_line := ""
@export var phase2_line := ""
@export var spare_line := ""
@export var kill_line := ""
## lectura de las frases: caracteres por segundo y tiempo minimo en pantalla; tamano de letra del bocadillo
@export var line_cps := 14.0
@export var line_min := 2.4
@export var line_font := 34


func read_time(text: String) -> float:
	return maxf(line_min, text.length() / line_cps)
@export var spare_soul := 15.0
@export var kill_soul := -15.0
## segundos que hay que mantener pulsado para decidir
@export var decide_hold := 1.0
