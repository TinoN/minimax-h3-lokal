"""Erzeugt API-Workflows für die ComfyUI-Oberfläche: ein einziger Workflow je Variante, mit H3PromptMac statt zwei Workflows.

Aufruf: venv/bin/python -I scripts/make_workflows.py   -> workflows/api/h3_<variante>_api.json
"""

import json
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(__file__))
import run  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def graph(mode, steps, width=864, height=480, length=124, seed=42, prompt=run.PROMPT, prefix=None):
    a = SimpleNamespace(mode=mode, steps=steps, width=width, height=height, length=length, seed=seed, strength=1.0, low_vram=False,
                        unet="minimax_h3_fl2va_pruned_int8_convrot.safetensors", clip="qwen3vl_32b_minimax_h3_int8_convrot.safetensors",
                        prompt=prompt, prefix=prefix or f"h3_{mode}{steps}", cond="")
    g = run.build(a)
    g["131"] = {"class_type": "H3PromptMac", "inputs": {"clip_name": a.clip, "vae": ["119", 0], "prompt": prompt,
                                                         "width": width, "height": height, "length": length}}
    return g


if __name__ == "__main__":
    for mode, steps, name in (("pi", 4, "pi_h3_4_schritte"), ("larry", 6, "larry_6_schritte"), ("base", 20, "grundmodell_20_schritte")):
        p = os.path.join(ROOT, "workflows", "api", f"h3_{name}_api.json")
        json.dump(graph(mode, steps), open(p, "w"), indent=1)
        print(p)
