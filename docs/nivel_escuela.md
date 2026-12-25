# Nivel: la escuela, fase 1

Se abre con `jugar_escuela.bat` (escena `scenes/escuela.tscn`). El nivel anterior sigue en `jugar.bat`.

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
