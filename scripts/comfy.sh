#!/bin/zsh
# Startet ComfyUI für MiniMax H3 auf dem Mac Studio.
# --gpu-only: Textencoder auf der Grafik (Prozessor: ~100 min pro Prompt mit int8)
# --cache-ram 30: Textencoder nach dem Prompt entladen, bevor das Hauptmodell geladen wird
cd ~/programming/h3-test/ComfyUI
exec ../venv/bin/python main.py --listen 127.0.0.1 --port 8188 --gpu-only --cache-ram 30
