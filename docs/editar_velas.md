# Editar las velas de la escuela

Las velas se mueven **en cada sala**, igual que los muebles: `scenes/salas/escuela/<id>.tscn` (N1, K2, S1...). Lo que guardas
ahí es lo que sale en el juego. `scenes/velas_escuela.tscn`, donde estaban antes, ya no cuenta.

## Mover una vela

1. En **FileSystem**, doble clic en la sala, por ejemplo `scenes/salas/escuela/N1.tscn`.
2. Clic en la vela y arrástrala. Si cuesta cogerla, elígela en **Scene**, dentro de **Velas**.
3. **Ctrl+S** y **F5** para verla en el juego.

Para moverla fino, apaga la rejilla con **Mayús+G** o cambia los números de **Position** en **Inspector**. La vela se
ajusta sola al píxel entero. La posición es el **pie** de la pieza, abajo en el centro.

## Cambiar, añadir, borrar

- **Cambiar**, en **Inspector**:
  - **Tipo**: pared, mesa, pie, candelabro o cirio;
  - **Mirando**: derecha o izquierda; en la de pared, la placa queda al otro lado;
  - **Tamano**: el de la llama;
  - **Luz**: sí o no;
  - **Alcance**: en px, 0 = el de su tipo (al elegir la vela se ve como un círculo);
  - **Intensidad**: 0 = la de su tipo.
- **Añadir:** clic en una vela, **Ctrl+D** y arrastra la copia. Si la sala no tiene ninguna, arrastra
  `scenes/fx/vela.tscn` desde **FileSystem** hasta el nodo **Velas**.
- **Borrar:** clic y **Supr**.

## Comprobar (opcional)

`python tools/artgen/velas_sitios.py`, desde la carpeta del proyecto, avisa de las velas sin apoyo (metidas en roca,
flotando o delante de un mueble) en `art/velas/informe.txt`. No mueve nada.
