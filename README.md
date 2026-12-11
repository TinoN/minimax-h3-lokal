# MiniMax H3 lokal auf dem Mac Studio

Text zu Video mit Ton (MiniMax H3) auf einem Mac Studio M1 Max mit 64 GB, über ComfyUI.
Ergebnisse, Rechenzeiten und Videos: siehe die GitHub Page dieses Repos (`index.html`).

- `index.html` wird von `build.py` aus `data/` erzeugt (`python3 build.py`, mit Videos: `python3 build.py --videos`).
- `scripts/`: Download, Start von ComfyUI, einzelne Läufe und die ganze Messreihe.
- `comfyui-nodes/h3_condcache.py`: speichert das Prompt-Ergebnis, damit Textencoder und Hauptmodell nie gleichzeitig im Speicher sind.
- `workflows/`: ComfyUI-Workflows zum Importieren.

Dieses Repo enthält keine Modelldateien.
Alle Videos und Standbilder sind KI-generiert.

MiniMax H3 is licensed under the MiniMax H3 Community License Agreement, Copyright © 2026 MiniMax. All Rights Reserved.
