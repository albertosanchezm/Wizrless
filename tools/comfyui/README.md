# Generador de sprites (ComfyUI)

Adaptado del de Returnless. Genera sprites pixel‑art con Flux dev + LoRA `ume_modern_pixelart`, quita el fondo,
los reduce a cuadrícula real y limita la paleta. Estilo y tamaños tomados de `design/art/art-bible.md`.

## Antes de empezar
1. Abrir **ComfyUI Desktop** (API en `http://127.0.0.1:8000`).
2. Tener en ComfyUI: `models/checkpoints/flux_dev.safetensors`, `models/loras/ume_modern_pixelart.safetensors`
   y el nodo personalizado **ComfyUI‑RMBG** (es lo mismo que usa Returnless, así que ya debería estar).

## Tipos (`--kind`)
| kind | tamaño final | colores | fondo | para |
|---|---|---|---|---|
| character | 64×64 | 16 | quitado | Halbert y PNJ (frames de 64 como `player_idle_run_attack.png`) |
| enemy | 64×64 | 16 | quitado | soldados de la orden, criaturas |
| boss | 128×128 | 24 | quitado | jefes (Devium…) |
| spell | 32×32 | 12 | quitado | proyectiles y efectos; usar `--element` |
| prop | 32×32 | 12 | quitado | objetos, pickups |
| tile | 32×32 | 12 | se mantiene | tiles de pared/suelo (arte bible: 16 o 32) |
| icon | 32×32 | 12 | quitado | iconos de HUD |

`--element`: fire (magenta‑carmesí), ice (cian eléctrico), shadow (violeta), lightning (amarillo ácido),
conjuration (ámbar dorado), dissolution (verde ácido).

## Ejemplos
```
python tools/comfyui/sprite_gen.py "young wizard in long grey hooded robes, idle pose" --kind character --name halbert_idle --variants 4
python tools/comfyui/sprite_gen.py "armored soldier of the order with spear" --kind enemy --name soldier
python tools/comfyui/sprite_gen.py "fireball projectile" --kind spell --element fire --name fireball
python tools/comfyui/sprite_gen.py "cracked gothic stone wall with moss" --kind tile --name wall_moss
python tools/comfyui/sprite_gen.py "..." --print-prompt     # ver el prompt y tamaño sin generar
python tools/comfyui/sprite_gen.py "..." --ui wf.json       # exportar el workflow para abrirlo en ComfyUI
python tools/comfyui/sprite_gen.py "seed pod with spores" --kind spell --name spore_pod_v2 --init-image assets/sprites/ai/spell/spore_pod_raw_00001_.png --denoise 0.6
```
- `--init-image PATH`: imagen local de partida (img2img); se sube a ComfyUI y sustituye al latente vacío.
- `--denoise F` (0.6 por defecto, solo con `--init-image`): cuánto se aleja de la base (bajo = más parecido).
Salida en `assets/sprites/ai/<kind>/`: `<name>_00001_.png` (sprite), `_xN` (vista ampliada) y `_raw` (1024 px).
Repetir con la misma `--seed` da el mismo resultado; `--variants N` prueba N semillas seguidas.

## Límites
- Una imagen estática por llamada; no genera hojas de animación. Para frames, fija `--seed` y cambia la pose en el prompt,
  y retoca en Aseprite.
- `ImageQuantize` elige los colores solo: no fuerza la paleta exacta del art bible. Revisa a mano que el mundo quede
  desaturado y los hechizos en su familia.
- Prompts en inglés.

## Paleta maestra (`palette.py`)
El sprite final se ajusta solo a la paleta del art bible (sección 4): `world` (23 colores: mundo en 3 tonos,
contorno y Fracture White) para personajes, enemigos, props y tiles; `spell` para `--kind spell`
(con `--element`, solo esa familia más el mundo). Se cambia con `--palette world|spell|none`.
También funciona suelto sobre cualquier PNG (Solstice, Aseprite…):
```
python tools/comfyui/palette.py sprite.png --palette world --preview 8
python tools/comfyui/palette.py --swatch paleta.png      # ver las paletas
```
Necesita Pillow (`pip install pillow`).

## Solstice (`solstice_gen.py`)
Segundo generador, con el pack [Pixel Art Nodes](https://github.com/thalismind/comfyui-pixel-art-nodes) (Apache-2.0) instalado en `C:\ComfyUI_models\custom_nodes\comfyui-pixel-art-nodes`. Solstice 62M dibuja el sprite **directamente a 32×32 con alfa** (sin VAE, KSampler ni reducción desde 1024 px), así que sale con contorno limpio y sin píxeles sueltos. Tarda unos 2 s por sprite. La primera ejecución descarga el modelo (`models/pixel_art/`) y el codificador de texto (`models/text_encoders/`) y tarda más.
```
python tools/comfyui/solstice_gen.py "young wizard in grey hooded robes, idle" --kind character --name halbert_idle --variants 4
python tools/comfyui/solstice_gen.py "armored soldier with spear" --kind enemy --name order_soldier --seed 123
```
- Mismas opciones que `sprite_gen.py`: `prompt`, `--kind`, `--name`, `--variants`, `--seed`, `--server`.
- Guarda `<name>_solstice_NNNNN_.png` (32×32, ajustado a la paleta `world`, o `spell` con `--kind spell`) y `<name>_solstice_x8_NNNNN_.png` (vista previa) en `assets/sprites/ai/<kind>/`.
- `--encoder`: por defecto **Solstice Prism 140M** (~0,5 GB, sin token). `Solstice T5Gemma-2b fp8` (2,6 GB) es el codificador original. `Solstice (HF cache)` pesa 11 GB y está restringido en Hugging Face.
- `--student`: `student-20-step` (Turbo, por defecto), `teacher` (Regular, 30 pasos, más lento y algo más fino) o `student-10/5/2-step`.
- Solo hace 32×32: va bien para enemigos pequeños, props e iconos. Para el jugador (64×64) sigue usando `sprite_gen.py`, o la cabeza de 64 px del pack (`PixelArtHeadSampler`).
- Comparativa con Flux: `assets/sprites/ai/compare_flux_vs_solstice.png`.
