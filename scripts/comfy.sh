#!/bin/zsh
# Startet ComfyUI für MiniMax H3 auf dem Mac (Python-Umgebung von ComfyUI vorher aktivieren).
# --gpu-only: Textencoder auf der Grafik (Prozessor: ~100 min pro Prompt mit int8)
# --cache-ram 30: Zwischenergebnisse früher freigeben. Den Textencoder gibt das allein nicht frei,
#   dafür sorgt der Node "H3 Prompt (Mac)" aus comfyui-nodes/h3_condcache.py.
cd "${1:-$HOME/ComfyUI}"  # Aufruf: scripts/comfy.sh <Pfad zu ComfyUI>
exec python main.py --listen 127.0.0.1 --port 8188 --gpu-only --cache-ram 30
