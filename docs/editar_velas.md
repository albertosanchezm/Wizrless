# Editar las velas de la escuela

Las velas de la escuela están en **`scenes/velas_escuela.tscn`**. El juego las lee de ahí y de nada más: lo que
dejes en esa escena es lo que sale en el juego, en el mismo píxel. Ningún script la sobrescribe. El generador
(`tools/artgen/velas_escena.py`) solo añade salas que aún no estén en ella, y `velas_sitios.py` solo avisa.

![La escena con la referencia del nivel detrás, la rejilla de 16 px y una vela seleccionada con su alcance](captures/editar_velas.png)

*(Es un dibujo de la escena hecho con los mismos datos que usa el editor, no una captura de pantalla del editor.)*

## La primera vez

1. Si el editor ya estaba abierto, ve a **Proyecto → Recargar proyecto actual**, para que reconozca la clase nueva `Vela`.
2. En **Sistema de archivos**, abre `scenes/` y haz doble clic en **`velas_escuela.tscn`**.
3. Ajusta la rejilla una vez:
   1. En la barra de arriba del visor 2D, activa el imán **Usar ajuste de rejilla** (o pulsa Mayús+G).
   2. En el menú de los tres puntos de al lado, elige **Configurar ajuste…** y pon:
      - Paso de rejilla (*Grid Step*): **4 × 4**, que es 1 px de juego (la escena está a escala 4);
      - Línea principal cada (*Primary Line Every*): **16**, que es una casilla;
      - Desplazamiento (*Offset*): 0.

   Aunque no ajustes la rejilla, cada vela se coloca sola en el píxel entero al soltarla. La escena dibuja además una rejilla tenue de 16 px; se quita con la casilla **Rejilla 16** del nodo raíz.

## Qué hay en la escena

- **VelasEscuela**: el nodo raíz, con candado. Detrás se ve el nivel tal como sale en el juego (fondos, muros,
  plataformas y muebles), sin personajes ni velas y algo aclarado. Esa referencia no se puede seleccionar ni mover,
  no se guarda en la escena y no entra en el juego. La casilla **Ver referencia** la oculta.
- Un nodo por sala: **«N1 Celda»**, **«G3-G4 Gran salón»**… También llevan candado, para no mover una sala entera
  sin querer.
- Dentro de cada sala, sus velas (**Vela 1**, **Vela 2**…). La posición es el **pie** de la pieza, abajo en el
  centro, en píxeles de juego. Al seleccionar una vela se ve su pie (rayita verde) y el alcance de su luz (círculo).

## Mover, cambiar, duplicar, borrar y añadir velas

- **Mover**: haz clic en la vela en el visor (o en el árbol **Escena**) y arrástrala con el modo **Mover** (tecla W)
  o el modo **Seleccionar** (Q). Con el ajuste de rejilla activado, las flechas la mueven de 1 px en 1 px.
- **Cambiar**: en el **Inspector**:
  - **Tipo**: pared, mesa, pie, candelabro o cirio;
  - **Mirando**: derecha o izquierda; en la de pared, la placa queda al otro lado;
  - **Tamano**: el de la llama;
  - **Luz**: sí o no;
  - **Alcance**: en px, 0 = el de su tipo;
  - **Intensidad**: 0 = la de su tipo.
- **Duplicar**: selecciona la vela y pulsa **Ctrl+D**; la copia sale en el mismo sitio y se mueve.
- **Borrar**: selecciona la vela y pulsa **Supr**.
- **Añadir**: selecciona la sala en el árbol **Escena** y pulsa el botón de la cadena, **Instanciar escena hija**
  (Ctrl+Mayús+A). Elige `scenes/fx/vela.tscn` y muévela a su sitio. También puedes arrastrar `vela.tscn` desde
  **Sistema de archivos** hasta el nodo de la sala en el árbol.
- Una vela tiene que colgar de la sala donde está; da igual el nombre que le pongas.
- **Sala terminada**: selecciónala y marca en el Inspector **Revisada Por Alberto**. Así ningún generador la toca;
  por ejemplo, las tandas siguientes no le añadirán velas.

## Probar

1. Guarda la escena con **Ctrl+S**.
2. Pulsa **F5** (ejecutar el proyecto): las velas salen donde las dejaste, con su llama de partículas, su luz y el
   hollín en la pared.

## Comprobar (opcional)

Para ver la lista de velas sin apoyo (metidas en roca, flotando o delante de un mueble), ejecuta en PowerShell desde
la carpeta del proyecto:

```powershell
python tools/artgen/velas_sitios.py
```

Solo avisa en `art/velas/informe.txt`; no mueve nada. Para comprobar también qué velas quedan tapadas por algo del
juego, hornea antes con las velas (lo explica el apartado siguiente, con `hornear_velas_con_velas.json`).

## Si la referencia está vieja

Cuando cambian el nivel, los fondos o los muebles, el nodo raíz muestra un **triángulo amarillo** con el aviso «La
referencia está vieja» (también sale en la salida del editor). Para rehornearla:

1. Ejecuta en PowerShell desde la carpeta del proyecto. Tarda un minuto: abre el juego, recorre las salas y se cierra solo.

   ```powershell
   $env:RUTA="tools/pilotos/hornear_velas.json"; & "$HOME\Desktop\Godot_v4.8-stable_win64.exe" --path . -- --demo-nivel
   ```

2. En el editor, vuelve a abrir la escena con **Escena → Recargar escena guardada**.

Las imágenes van a `tools/velas_ref/`, una por sala. Godot no importa esa carpeta y no entra en el juego.
