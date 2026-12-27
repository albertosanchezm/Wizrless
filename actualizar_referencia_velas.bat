@echo off
rem Rehornea la referencia del nivel que se ve detras de las velas en scenes/velas_escuela.tscn (docs/editar_velas.md).
rem Abre el juego, recorre las salas y se cierra solo (un minuto). Luego, en el editor: Escena - Recargar escena guardada.
cd /d "%~dp0"
set RUTA=tools/pilotos/hornear_velas.json
"%USERPROFILE%\Desktop\Godot_v4.8-stable_win64.exe" --path . -- --demo-nivel
echo.
echo Referencia de velas actualizada. En el editor: Escena - Recargar escena guardada.
pause
