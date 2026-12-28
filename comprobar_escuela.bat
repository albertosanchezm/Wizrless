@echo off
rem Comprueba que la escuela se puede recorrer: suelos, saltos, enemigos, altares y secretos. Solo lee.
rem Guarda antes las salas en el editor: lee lo que hay en el disco.
cd /d "%~dp0"
chcp 65001 >nul
"%USERPROFILE%\Desktop\Godot_v4.8-stable_win64.exe" --headless --path . --script res://scripts/herramientas/comprobar_nivel.gd
pause
