# Nivel: la escuela, fase 1

Es el nivel del juego: se abre con `jugar.bat` o con F5 en Godot (escena `scenes/escuela.tscn`).

**Inicio temporal junto a Devium:** con `Ajustes.inicio_en_arena := true`, Halbert empieza y reaparece en la escalinata
del patio trasero y no se guarda partida. Con `false` empieza en la celda.

- **Datos:** `data/levels/escuela_fase1.json`, 26 pantallas de la celda al patio de la fuente. Lo genera `plano_fase1.py`,
  que está en los archivos del proyecto (wizardless/escuela) y comprueba que se puede recorrer; no editar el JSON a mano.
- **Claves nuevas del JSON:** `altares`, `curaciones` y `emboscada` (varias por nivel), `muros_falsos`, `zonas_secretas`,
  `cierres`, `cerradas_al_empezar`, `piezas`, `cielo_abierto`, `piloto`. Un nivel sin ellas se comporta como antes.
- **Muros falsos y zonas secretas:** `scripts/level_secrets.gd`. Los muros caen con la Descarga (golpe de 30 o más); el
  Dardo no los rompe.
- **Arte provisional:** `tools/artgen/pixel/escuela_piezas.py` dibuja `assets/props/escuela/`.
- **Piloto:** `scripts/escuela_pilot.gd`. Con `-- --demo-nivel` y la variable `RUTA` (JSON de pasos) recorre el nivel.

Pendiente: Paso, Apertura y Mano no existen, así que sus zonas quedan cerradas; las cartas y la página se recogen pero no
hacen nada; lo recogido no se guarda entre partidas; los altares esperan su dibujo definitivo.

## Muros, fondos y primer plano

- **Muros** (todos los niveles): `tools/artgen/pixel/muros.py` dibuja paños de 8x8 casillas en
  `assets/environment/castillo_px/`: sillar, mampostería y ladrillo. `scripts/room.gd` elige el trozo por posición y pone
  encima el canto (losas del suelo, dintel y esquinas). El material de cada sala sale de `fondos.json`.
- **Fondos** (`"fondos": "escuela_hd"` en el JSON del nivel): una imagen realista por sala con filtro pixel art, y un panorama del
  castillo para el patio. `tools/artgen/fondos_hd.py` las genera con ComfyUI (`gen`), recorta las columnas (`cut`) y lleva al
  juego las elegidas (`game`), aclaradas a una luz pareja y con el filtro: píxel nativo como el de Halbert, 40 colores
  y trama. El tamaño sale de la sala, así que si cambia el plano hay que repetir `game`. Las pruebas quedan en `art/fondos_escuela/` (fuera de git; cada una
  sale otra vez con su semilla). Para cambiar una sala: generar otra semilla con `--solo n3 --seed0 200`, anotarla en
  `ELEGIDOS` y ejecutar `game`. Las pinta `scripts/escuela_fondos.gd`; ahí están los tonos y el parallax.
- **Primer plano**: columnas delante de los personajes en A2-A3, G3-G4, K2 y S1. Se apagan con `Ajustes.primer_plano`.
