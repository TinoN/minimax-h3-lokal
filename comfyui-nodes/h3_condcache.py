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


def _to_cpu(x):
    if isinstance(x, torch.Tensor):
        return x.detach().to("cpu")
    if isinstance(x, dict):
        return {k: _to_cpu(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return type(x)(_to_cpu(v) for v in x)
    return x


class H3PromptMac:
    """Lädt den Textencoder, kodiert den Prompt und gibt den Textencoder sofort wieder frei.

    Ersatz für CLIPLoader + MiniMaxH3ImageToVideo in einem einzigen Workflow: Da der Textencoder nur innerhalb
    dieses Nodes existiert, landet er nicht im Cache von ComfyUI und belegt beim Rechnen keinen Speicher.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "clip_name": (folder_paths.get_filename_list("text_encoders"),),
            "vae": ("VAE",),
            "prompt": ("STRING", {"multiline": True, "dynamicPrompts": True}),
            "width": ("INT", {"default": 864, "min": 32, "max": 16384, "step": 32}),
            "height": ("INT", {"default": 480, "min": 32, "max": 16384, "step": 32}),
            "length": ("INT", {"default": 124, "min": 5, "max": 3600, "step": 17,
                               "tooltip": "Frames bei 24 fps (124 = 5 s); trainiert für etwa 124 bis 362"}),
        }}

    RETURN_TYPES = ("CONDITIONING", "LATENT")
    RETURN_NAMES = ("positive", "latent")
    FUNCTION = "encode"
    CATEGORY = "h3-test"

    def encode(self, clip_name, vae, prompt, width, height, length):
        import gc

        import comfy.model_management as mm
        import nodes
        from comfy_extras.nodes_minimax_h3 import MiniMaxH3ImageToVideo

        clip = nodes.CLIPLoader().load_clip(clip_name, "minimax")[0]
        out = MiniMaxH3ImageToVideo.execute(clip, vae, prompt, width, height, length)
        cond, latent = _to_cpu(out.args[0]), _to_cpu(out.args[1])
        del clip, out
        gc.collect()
        mm.cleanup_models_gc()
        mm.cleanup_models()
        gc.collect()
        mm.soft_empty_cache(True)
        return (cond, latent)


NODE_CLASS_MAPPINGS = {"H3SaveConditioning": H3SaveConditioning, "H3LoadConditioning": H3LoadConditioning, "H3PromptMac": H3PromptMac}
NODE_DISPLAY_NAME_MAPPINGS = {"H3PromptMac": "H3 Prompt (Mac, gibt Textencoder frei)"}
