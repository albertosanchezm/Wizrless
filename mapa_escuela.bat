@echo off
rem Lee las salas de scenes/nivel_escuela.tscn (no las cambia) y deja data/mapa_escuela.json, su esquema
rem docs/captures/mapa_escuela.png y el volcado data/levels/escuela_fase1.json que usan los generadores de fondos.
cd /d "%~dp0"
chcp 65001 >nul
"%USERPROFILE%\Desktop\Godot_v4.8-stable_win64.exe" --headless --path . --script res://scripts/herramientas/volcar_nivel.gd
python tools\mapa_escuela.py
pause
