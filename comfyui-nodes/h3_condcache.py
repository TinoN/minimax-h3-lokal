"""Speichert und lädt H3-Conditioning (Prompt-Ergebnis plus leeres Latent) als Datei.

Zweck: Textencoder (27 GB) und Hauptmodell (21 GB) nie gleichzeitig im Speicher.
Auf dem Mac (gemeinsamer Speicher) gibt ComfyUI den Textencoder innerhalb eines Workflows nicht frei;
deshalb läuft das Kodieren als eigener Workflow, danach POST /free, dann das Rechnen.
"""

import os

import torch

import folder_paths

DIR = os.path.join(folder_paths.get_output_directory(), "conditioning")


def _path(name):
    return os.path.join(DIR, os.path.basename(name) + ".pt")


class H3SaveConditioning:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"conditioning": ("CONDITIONING",), "latent": ("LATENT",), "name": ("STRING", {"default": "h3"})}}

    RETURN_TYPES = ()
    OUTPUT_NODE = True
    FUNCTION = "save"
    CATEGORY = "h3-test"

    def save(self, conditioning, latent, name):
        os.makedirs(DIR, exist_ok=True)
        torch.save({"conditioning": conditioning, "latent": latent}, _path(name))
        return {}


class H3LoadConditioning:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"name": ("STRING", {"default": "h3"})}}

    RETURN_TYPES = ("CONDITIONING", "LATENT")
    FUNCTION = "load"
    CATEGORY = "h3-test"

    @classmethod
    def IS_CHANGED(cls, name):
        p = _path(name)
        return os.path.getmtime(p) if os.path.exists(p) else float("nan")

    def load(self, name):
        d = torch.load(_path(name), map_location="cpu", weights_only=False)
        return (d["conditioning"], d["latent"])


NODE_CLASS_MAPPINGS = {"H3SaveConditioning": H3SaveConditioning, "H3LoadConditioning": H3LoadConditioning}
