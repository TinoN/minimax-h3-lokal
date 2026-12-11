"""Misst Schärfe, Flüssigkeit und Ton aller Videos der Messreihe; Ergebnis in logs/qualitaet.json.

Schärfe: Varianz des Laplace-Filters auf Graustufen (höher = mehr Kanten/Details), Mittel über alle Bilder.
Flüssigkeit: mittlere Änderung zwischen aufeinanderfolgenden Bildern (Bewegungsmenge),
  Sprünge (größte Änderung geteilt durch den Median; hoch = Ruckler/Schnitt) und Flackern
  (Schwankung der Bildhelligkeit von Bild zu Bild nach Abzug des gleitenden Mittels).
Ton: Lautheit (RMS in dBFS), Anteil stiller Abschnitte, und Whisper: erkannte Sprache, Text und Sicherheit.

Aufruf: venv/bin/python -I scripts/quality.py
"""

import json
import os

import av
import numpy as np
from faster_whisper import WhisperModel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "ComfyUI", "output")


def gray(f):
    a = f.to_ndarray(format="rgb24").astype(np.float32)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def laplace_var(g):
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(lap.var())


def video_metrics(path):
    c = av.open(path)
    sharp, diffs, means, prev = [], [], [], None
    for f in c.decode(video=0):
        g = gray(f)
        sharp.append(laplace_var(g))
        means.append(float(g.mean()))
        if prev is not None:
            diffs.append(float(np.abs(g - prev).mean()))
        prev = g
    d = np.array(diffs)
    m = np.array(means)
    k = 9
    smooth = np.convolve(m, np.ones(k) / k, mode="same")
    flicker = float(np.abs(m - smooth)[k:-k].mean())
    return {"schaerfe": round(float(np.mean(sharp)), 1), "bewegung": round(float(d.mean()), 2),
            "spruenge": round(float(d.max() / np.median(d)), 2), "flackern": round(flicker, 3)}


def audio_samples(path):
    c = av.open(path)
    s = c.streams.audio[0]
    rs = av.AudioResampler(format="flt", layout="mono", rate=16000)
    out = []
    for fr in c.decode(s):
        for r in rs.resample(fr):
            out.append(r.to_ndarray().reshape(-1))
    return np.concatenate(out).astype(np.float32)


def audio_metrics(x, model):
    rms = float(np.sqrt((x ** 2).mean()) + 1e-12)
    win = 1600  # 0,1 s
    seg = x[: len(x) // win * win].reshape(-1, win)
    seg_db = 20 * np.log10(np.sqrt((seg ** 2).mean(axis=1)) + 1e-12)
    segs, info = model.transcribe(x, beam_size=5, vad_filter=False)
    segs = list(segs)
    text = " ".join(s.text.strip() for s in segs).strip()
    return {"lautheit_dbfs": round(20 * np.log10(rms), 1), "still_anteil": round(float((seg_db < -50).mean()), 2),
            "sprache": info.language, "sprache_sicher": round(info.language_probability, 2),
            "sprache_wahrsch": round(float(np.mean([1 - s.no_speech_prob for s in segs])) if segs else 0.0, 2),
            "avg_logprob": round(float(np.mean([s.avg_logprob for s in segs])) if segs else 0.0, 2),
            "text": text}


def main():
    runs = {}
    for line in open(os.path.join(ROOT, "logs", "runs.jsonl")):
        d = json.loads(line)
        if d.get("ok") == "success" and d.get("files"):
            runs[d["prefix"]] = d
    model = WhisperModel("small", device="cpu", compute_type="int8")
    res = {}
    for p, d in sorted(runs.items()):
        path = os.path.join(OUT, d["files"][0])
        r = video_metrics(path)
        r.update(audio_metrics(audio_samples(path), model))
        res[p] = r
        print(p, json.dumps(r, ensure_ascii=False), flush=True)
    json.dump(res, open(os.path.join(ROOT, "logs", "qualitaet.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
