"""Startet einen MiniMax-H3-Lauf (Text zu Video, Comfy-Org int8; Grundmodell, Larry oder pi-H3) über die ComfyUI-API und misst ihn.

Aufruf: venv/bin/python scripts/run.py --width 608 --height 352 --length 56 --mode larry --prefix smoke
Ergebnis: eine Zeile JSON in logs/runs.jsonl, Video in ComfyUI/output/video/.
"""

import argparse
import hashlib
import json
import re
import subprocess
import threading
import time
import urllib.request
import uuid

import psutil

API = "http://127.0.0.1:8188"
PROMPT = (
    "A red panda stepping along a mossy log in a misty forest, soft morning light, cinematic, shallow depth of field.\n\n"
    "Audio: quiet forest ambience, distant birdsong, the soft crunch of moss under paws."
)


def build(a):
    """Graph wie die jeweilige Vorlage: base = offizielle Comfy-Org-Vorlage, larry = Larrys Beispiel, pi = Lakonik pi-H3-1_5.json
    (ohne BlockSparseAttention: deren schnelle Varianten brauchen NVIDIA/Triton, die eingebaute int8-Variante verschlechtert laut Lakonik)."""
    p = {
        "119": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "120": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
        "127": {"class_type": "UNETLoader", "inputs": {"unet_name": a.unet, "weight_dtype": "default"}},
        "131": {"class_type": "H3LoadConditioning", "inputs": {"name": a.cond}},
        "129": {"class_type": "RandomNoise", "inputs": {"noise_seed": a.seed}},
        "125": {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["129", 0], "guider": ["126", 0], "sampler": ["135", 0], "sigmas": ["124", 0], "latent_image": ["131", 1]}},
        "122": {"class_type": "VAEDecode", "inputs": {"samples": ["125", 0], "vae": ["119", 0]}},
        "121": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["125", 0], "vae": ["120", 0]}},
        "130": {"class_type": "CreateVideo", "inputs": {"images": ["122", 0], "fps": 24, "audio": ["121", 0]}},
        "92": {"class_type": "SaveVideo", "inputs": {"video": ["130", 0], "filename_prefix": f"video/{a.prefix}", "format": "auto", "codec": "auto"}},
    }
    if a.mode == "base":
        m = "127"
        p["135"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "res_multistep"}}
        p["124"] = {"class_type": "BasicScheduler", "inputs": {"model": [m, 0], "scheduler": "simple", "steps": a.steps, "denoise": 1.0}}
    elif a.mode == "larry":
        m = "134"
        p["134"] = {"class_type": "MiniMaxH3TurboLoRA", "inputs": {
            "model": ["127", 0], "lora_name": "minimax_h3_turbo_v4_step600_ema.safetensors",
            "strength": a.strength, "low_vram": a.low_vram}}
        p["135"] = {"class_type": "MiniMaxH3TurboSampler", "inputs": {}}
        p["124"] = {"class_type": "BasicScheduler", "inputs": {"model": [m, 0], "scheduler": "simple", "steps": a.steps, "denoise": 1.0}}
    elif a.mode == "pi":
        m = "119p"
        p["118p"] = {"class_type": "Load LakonLab Adapter", "inputs": {
            "model": ["127", 0], "adapter_name": "pi_h3_1_5_4step_adapter.safetensors", "adapter_strength": 1.0}}
        p["119p"] = {"class_type": "MiniMaxH3SigmaShift", "inputs": {"model": ["118p", 0], "shift_video": 12.0, "shift_audio": 3.0}}
        p["135"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}}
        p["124"] = {"class_type": "pi-Flow Scheduler", "inputs": {
            "model": [m, 0], "steps": a.steps, "min_raw_t": 0.0, "max_raw_t": 1.0, "final_step_size_scale": 0.5}}
    p["126"] = {"class_type": "BasicGuider", "inputs": {"model": [m, 0], "conditioning": ["131", 0]}}
    return p


def build_encode(a):
    """Eigener Workflow nur fürs Kodieren des Prompts; Ergebnis als Datei (Node h3_condcache)."""
    return {
        "119": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "128": {"class_type": "CLIPLoader", "inputs": {"clip_name": a.clip, "type": "minimax", "device": "default"}},
        "131": {"class_type": "MiniMaxH3ImageToVideo", "inputs": {
            "clip": ["128", 0], "vae": ["119", 0], "prompt": a.prompt,
            "width": a.width, "height": a.height, "length": a.length}},
        "140": {"class_type": "H3SaveConditioning", "inputs": {"conditioning": ["131", 0], "latent": ["131", 1], "name": a.cond}},
    }


def post(path, data):
    req = urllib.request.Request(f"{API}{path}", json.dumps(data).encode(), {"Content-Type": "application/json"})
    r = urllib.request.urlopen(req).read()
    return json.loads(r) if r else {}


def run_prompt(graph):
    pid = post("/prompt", {"prompt": graph, "client_id": str(uuid.uuid4())})["prompt_id"]
    while True:
        h = json.load(urllib.request.urlopen(f"{API}/history/{pid}"))
        if pid in h and h[pid].get("status", {}).get("completed") is not None:
            return h[pid]
        time.sleep(3)


def free():
    """Modelle entladen, Cache leeren, MPS-Speicher an macOS zurückgeben (wirkt, sobald die Warteschlange leer ist)."""
    post("/free", {"unload_models": True, "free_memory": True})
    time.sleep(5)


def footprint_gb(pid):
    """Speicher des Prozesses wie macOS ihn zählt (inkl. Grafik); RSS sieht MPS-Speicher nicht."""
    try:
        out = subprocess.run(["footprint", "-p", str(pid)], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r"Footprint: ([\d.]+) (GB|MB)", out)
        return float(m.group(1)) / (1 if m.group(2) == "GB" else 1024) if m else 0.0
    except Exception:
        return 0.0


def comfy_pid():
    for p in psutil.process_iter(["cmdline"]):
        cmd = p.info["cmdline"] or []
        if any("main.py" in c for c in cmd) and "--port" in cmd and "8188" in cmd:
            return p
    raise SystemExit("ComfyUI läuft nicht")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=608)
    ap.add_argument("--height", type=int, default=352)
    ap.add_argument("--length", type=int, default=56, help="Frames, 17k+5")
    ap.add_argument("--mode", choices=["base", "larry", "pi"], default="larry")
    ap.add_argument("--steps", type=int, default=None, help="Standard: base 20, larry 6, pi 4")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--low-vram", action="store_true")
    ap.add_argument("--unet", default="minimax_h3_fl2va_pruned_int8_convrot.safetensors")
    ap.add_argument("--clip", default="qwen3vl_32b_minimax_h3_int8_convrot.safetensors")
    ap.add_argument("--prompt", default=PROMPT)
    ap.add_argument("--prefix", default="h3")
    a = ap.parse_args()
    if a.steps is None:
        a.steps = {"base": 20, "larry": 6, "pi": 4}[a.mode]

    key = hashlib.sha1(f"{a.clip}|{a.prompt}|{a.width}|{a.height}|{a.length}".encode()).hexdigest()[:12]
    a.cond = f"cond_{key}"
    proc = comfy_pid()
    peak = {"rss": 0, "swap": 0, "fp": 0.0}
    done = threading.Event()

    def sample():
        while not done.is_set():
            try:
                peak["rss"] = max(peak["rss"], proc.memory_info().rss)
            except psutil.Error:
                pass
            peak["swap"] = max(peak["swap"], psutil.swap_memory().used)
            n["i"] += 1
            if n["i"] % 15 == 0:
                peak["fp"] = max(peak["fp"], footprint_gb(proc.pid))
            time.sleep(1)

    n = {"i": 0}

    threading.Thread(target=sample, daemon=True).start()
    swap0 = psutil.swap_memory().used
    t0 = time.time()
    enc_s = 0.0
    import os
    cond_file = os.path.join(os.path.dirname(__file__), "..", "ComfyUI", "output", "conditioning", a.cond + ".pt")
    if not os.path.exists(cond_file):
        free()
        h = run_prompt(build_encode(a))
        enc_s = round(time.time() - t0, 1)
        if h["status"].get("status_str") != "success" or not os.path.exists(cond_file):
            h["status"]["messages"] = h["status"].get("messages", [])
            done.set()
            st = h["status"]
            rec = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "prefix": a.prefix, "ok": "encode_failed", "seconds": enc_s,
                   "messages": [m for m in st.get("messages", []) if m[0] in ("execution_error", "execution_interrupted")]}
            print(json.dumps(rec, ensure_ascii=False))
            with open("logs/runs.jsonl", "a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            return
    free()  # immer: nie zwei Modellvarianten (z. B. Larry und pi-H3) gleichzeitig im Speicher
    h = {"x": run_prompt(build(a))}
    pid = "x"
    done.set()
    st = h[pid]["status"]
    out = [v for o in h[pid].get("outputs", {}).values() for k in o.values() if isinstance(k, list) for v in k if isinstance(v, dict) and "filename" in v]
    rec = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"), "prefix": a.prefix, "ok": st.get("status_str"),
        "seconds": round(time.time() - t0, 1), "encode_seconds": enc_s, "width": a.width, "height": a.height, "length": a.length,
        "steps": a.steps, "mode": a.mode, "seed": a.seed, "strength": a.strength, "low_vram": a.low_vram, "unet": a.unet,
        "peak_rss_gb": round(peak["rss"] / 1e9, 1), "peak_footprint_gb": round(peak["fp"], 1), "swap_start_gb": round(swap0 / 1e9, 1), "swap_peak_gb": round(peak["swap"] / 1e9, 1),
        "files": [o.get("subfolder", "") + "/" + o["filename"] for o in out],
        "messages": [m for m in st.get("messages", []) if m[0] in ("execution_error", "execution_interrupted")],
    }
    print(json.dumps(rec, ensure_ascii=False))
    with open("logs/runs.jsonl", "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
